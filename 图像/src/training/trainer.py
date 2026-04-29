import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torch.utils.tensorboard import SummaryWriter
from tqdm import tqdm
import os
import time
from typing import Optional, List, Dict, Any
import copy

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.utils.logger import Logger, AverageMeter, setup_logger
from src.utils.config import Config
from src.training.optimizer import (
    create_optimizer, create_scheduler, get_lr,
    count_parameters, WarmupScheduler
)


class EarlyStopping:
    def __init__(self, patience: int = 10, min_delta: float = 0.0, mode: str = 'max'):
        self.patience = patience
        self.min_delta = min_delta
        self.mode = mode
        self.counter = 0
        self.best_score = None
        self.early_stop = False
    
    def __call__(self, score: float) -> bool:
        if self.best_score is None:
            self.best_score = score
            return False
        
        if self.mode == 'max':
            if score > self.best_score + self.min_delta:
                self.best_score = score
                self.counter = 0
            else:
                self.counter += 1
        else:
            if score < self.best_score - self.min_delta:
                self.best_score = score
                self.counter = 0
            else:
                self.counter += 1
        
        if self.counter >= self.patience:
            self.early_stop = True
            return True
        
        return False


class Trainer:
    def __init__(
        self,
        model: nn.Module,
        train_loader: DataLoader,
        val_loader: DataLoader,
        config: Config,
        device: Optional[torch.device] = None,
        logger: Optional[Logger] = None
    ):
        self.model = model
        self.train_loader = train_loader
        self.val_loader = val_loader
        self.config = config
        self.device = device or torch.device(
            'cuda' if torch.cuda.is_available()
            else 'mps' if torch.backends.mps.is_available()
            else 'cpu'
        )
        
        self.model.to(self.device)
        
        self.logger = logger or setup_logger()
        
        self.criterion = nn.CrossEntropyLoss(
            label_smoothing=config.regularization.label_smoothing
        )
        
        self.optimizer = create_optimizer(
            model=self.model,
            optimizer_name=config.training.optimizer,
            learning_rate=config.training.learning_rate,
            weight_decay=config.training.weight_decay,
            momentum=config.training.momentum
        )
        
        self.scheduler = create_scheduler(
            optimizer=self.optimizer,
            scheduler_name=config.training.scheduler,
            scheduler_params=config.training.scheduler_params,
            num_epochs=config.training.epochs
        )
        
        self.early_stopping = EarlyStopping(
            patience=config.training.patience,
            mode='max'
        ) if config.training.early_stopping else None
        
        self.save_dir = os.path.join(
            config.output.save_dir,
            config.output.experiment_name
        )
        os.makedirs(self.save_dir, exist_ok=True)
        os.makedirs(os.path.join(self.save_dir, 'models'), exist_ok=True)
        os.makedirs(os.path.join(self.save_dir, 'logs'), exist_ok=True)
        
        self.writer = SummaryWriter(os.path.join(self.save_dir, 'logs'))
        
        self.train_losses: List[float] = []
        self.train_accs: List[float] = []
        self.val_losses: List[float] = []
        self.val_accs: List[float] = []
        self.learning_rates: List[float] = []
        
        self.best_acc = 0.0
        self.best_model_state = None
        self.start_epoch = 0
        
        self._log_model_info()
    
    def _log_model_info(self):
        params_info = count_parameters(self.model)
        self.logger.info(f"Model Parameters: {params_info}")
        self.logger.info(f"Device: {self.device}")
        self.logger.info(f"Training Config: {self.config.training}")
    
    def train_epoch(self, epoch: int) -> tuple:
        self.model.train()
        
        loss_meter = AverageMeter('Loss')
        acc_meter = AverageMeter('Acc')
        
        pbar = tqdm(
            self.train_loader,
            desc=f'Epoch {epoch}/{self.config.training.epochs}',
            disable=not sys.stderr.isatty()
        )
        
        for batch_idx, (images, targets) in enumerate(pbar):
            images = images.to(self.device)
            targets = targets.to(self.device)
            
            self.optimizer.zero_grad()
            
            outputs = self.model(images)
            loss = self.criterion(outputs, targets)
            
            loss.backward()
            
            if self.config.training.gradient_clip > 0:
                nn.utils.clip_grad_norm_(
                    self.model.parameters(),
                    self.config.training.gradient_clip
                )
            
            self.optimizer.step()
            
            _, predicted = outputs.max(1)
            correct = predicted.eq(targets).sum().item()
            acc = 100.0 * correct / targets.size(0)
            
            loss_meter.update(loss.item(), images.size(0))
            acc_meter.update(acc, images.size(0))
            
            pbar.set_postfix({
                'loss': f'{loss_meter.avg:.4f}',
                'acc': f'{acc_meter.avg:.2f}%'
            })
        
        return loss_meter.avg, acc_meter.avg
    
    @torch.no_grad()
    def validate(self) -> tuple:
        self.model.eval()
        
        loss_meter = AverageMeter('Loss')
        acc_meter = AverageMeter('Acc')
        
        for images, targets in tqdm(
            self.val_loader,
            desc='Validating',
            disable=not sys.stderr.isatty()
        ):
            images = images.to(self.device)
            targets = targets.to(self.device)
            
            outputs = self.model(images)
            loss = self.criterion(outputs, targets)
            
            _, predicted = outputs.max(1)
            correct = predicted.eq(targets).sum().item()
            acc = 100.0 * correct / targets.size(0)
            
            loss_meter.update(loss.item(), images.size(0))
            acc_meter.update(acc, images.size(0))
        
        return loss_meter.avg, acc_meter.avg
    
    def train(self, num_epochs: Optional[int] = None):
        num_epochs = num_epochs or self.config.training.epochs
        
        self.logger.info(f"Starting training for {num_epochs} epochs...")
        
        for epoch in range(self.start_epoch + 1, num_epochs + 1):
            start_time = time.time()
            
            train_loss, train_acc = self.train_epoch(epoch)
            val_loss, val_acc = self.validate()
            
            current_lr = get_lr(self.optimizer)
            self.learning_rates.append(current_lr)
            
            if isinstance(self.scheduler, torch.optim.lr_scheduler.ReduceLROnPlateau):
                self.scheduler.step(val_acc)
            else:
                self.scheduler.step()
            
            self.train_losses.append(train_loss)
            self.train_accs.append(train_acc)
            self.val_losses.append(val_loss)
            self.val_accs.append(val_acc)
            
            epoch_time = time.time() - start_time
            
            self.logger.info(
                f"Epoch {epoch}/{num_epochs} | "
                f"Train Loss: {train_loss:.4f} | Train Acc: {train_acc:.2f}% | "
                f"Val Loss: {val_loss:.4f} | Val Acc: {val_acc:.2f}% | "
                f"LR: {current_lr:.6f} | Time: {epoch_time:.1f}s"
            )
            
            self.writer.add_scalar('Loss/train', train_loss, epoch)
            self.writer.add_scalar('Loss/val', val_loss, epoch)
            self.writer.add_scalar('Accuracy/train', train_acc, epoch)
            self.writer.add_scalar('Accuracy/val', val_acc, epoch)
            self.writer.add_scalar('Learning_rate', current_lr, epoch)
            
            is_best = val_acc > self.best_acc
            if is_best:
                self.best_acc = val_acc
                self.best_model_state = copy.deepcopy(self.model.state_dict())
                self.logger.info(f"New best accuracy: {self.best_acc:.2f}%")
            
            if epoch % self.config.output.save_interval == 0 or is_best:
                self.save_checkpoint(epoch, is_best)
            
            if self.early_stopping and self.early_stopping(val_acc):
                self.logger.info(f"Early stopping triggered at epoch {epoch}")
                break
        
        self.logger.info(f"Training completed. Best accuracy: {self.best_acc:.2f}%")
        self.writer.close()
        
        return {
            'train_losses': self.train_losses,
            'train_accs': self.train_accs,
            'val_losses': self.val_losses,
            'val_accs': self.val_accs,
            'learning_rates': self.learning_rates,
            'best_acc': self.best_acc
        }
    
    def save_checkpoint(self, epoch: int, is_best: bool = False):
        checkpoint = {
            'epoch': epoch,
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'scheduler_state_dict': self.scheduler.state_dict() if self.scheduler else None,
            'best_acc': self.best_acc,
            'train_losses': self.train_losses,
            'val_losses': self.val_losses,
            'train_accs': self.train_accs,
            'val_accs': self.val_accs,
            'config': self.config.to_dict()
        }
        
        checkpoint_path = os.path.join(
            self.save_dir, 'models', f'checkpoint_epoch_{epoch}.pth'
        )
        torch.save(checkpoint, checkpoint_path)
        
        if is_best:
            best_path = os.path.join(self.save_dir, 'models', 'best_model.pth')
            torch.save(checkpoint, best_path)
            self.logger.info(f"Best model saved to {best_path}")
    
    def load_checkpoint(self, checkpoint_path: str):
        checkpoint = torch.load(checkpoint_path, map_location=self.device)
        
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
        
        if checkpoint.get('scheduler_state_dict') and self.scheduler:
            self.scheduler.load_state_dict(checkpoint['scheduler_state_dict'])
        
        self.start_epoch = checkpoint['epoch']
        self.best_acc = checkpoint.get('best_acc', 0.0)
        self.train_losses = checkpoint.get('train_losses', [])
        self.val_losses = checkpoint.get('val_losses', [])
        self.train_accs = checkpoint.get('train_accs', [])
        self.val_accs = checkpoint.get('val_accs', [])
        
        self.logger.info(f"Loaded checkpoint from epoch {self.start_epoch}")
