import torch
import torch.nn as nn
from torch.optim import SGD, Adam, AdamW, RMSprop
from torch.optim.lr_scheduler import (
    StepLR, CosineAnnealingLR, ReduceLROnPlateau,
    MultiStepLR, ExponentialLR, OneCycleLR
)
from typing import Dict, Any, Optional, List


def create_optimizer(
    model: nn.Module,
    optimizer_name: str,
    learning_rate: float,
    weight_decay: float = 0.0,
    momentum: float = 0.9,
    **kwargs
) -> torch.optim.Optimizer:
    optimizer_name = optimizer_name.lower()
    
    params = model.parameters()
    
    if optimizer_name == 'sgd':
        optimizer = SGD(
            params,
            lr=learning_rate,
            momentum=momentum,
            weight_decay=weight_decay,
            nesterov=True
        )
    elif optimizer_name == 'adam':
        optimizer = Adam(
            params,
            lr=learning_rate,
            weight_decay=weight_decay,
            betas=(0.9, 0.999)
        )
    elif optimizer_name == 'adamw':
        optimizer = AdamW(
            params,
            lr=learning_rate,
            weight_decay=weight_decay,
            betas=(0.9, 0.999)
        )
    elif optimizer_name == 'rmsprop':
        optimizer = RMSprop(
            params,
            lr=learning_rate,
            weight_decay=weight_decay,
            momentum=momentum
        )
    else:
        raise ValueError(f"Unknown optimizer: {optimizer_name}")
    
    return optimizer


def create_scheduler(
    optimizer: torch.optim.Optimizer,
    scheduler_name: str,
    scheduler_params: Optional[Dict[str, Any]] = None,
    num_epochs: int = 100,
    steps_per_epoch: Optional[int] = None
) -> torch.optim.lr_scheduler._LRScheduler:
    scheduler_name = scheduler_name.lower()
    scheduler_params = scheduler_params or {}
    
    if scheduler_name == 'steplr':
        scheduler = StepLR(
            optimizer,
            step_size=scheduler_params.get('step_size', 30),
            gamma=scheduler_params.get('gamma', 0.1)
        )
    elif scheduler_name == 'multisteplr':
        scheduler = MultiStepLR(
            optimizer,
            milestones=scheduler_params.get('milestones', [50, 75]),
            gamma=scheduler_params.get('gamma', 0.1)
        )
    elif scheduler_name == 'cosineannealinglr':
        scheduler = CosineAnnealingLR(
            optimizer,
            T_max=scheduler_params.get('T_max', num_epochs),
            eta_min=scheduler_params.get('eta_min', 1e-6)
        )
    elif scheduler_name == 'exponentiallr':
        scheduler = ExponentialLR(
            optimizer,
            gamma=scheduler_params.get('gamma', 0.95)
        )
    elif scheduler_name == 'reducelronplateau':
        scheduler = ReduceLROnPlateau(
            optimizer,
            mode=scheduler_params.get('mode', 'max'),
            factor=scheduler_params.get('factor', 0.1),
            patience=scheduler_params.get('patience', 10),
            verbose=True
        )
    elif scheduler_name == 'onecyclelr':
        if steps_per_epoch is None:
            raise ValueError("steps_per_epoch is required for OneCycleLR")
        scheduler = OneCycleLR(
            optimizer,
            max_lr=optimizer.param_groups[0]['lr'],
            epochs=num_epochs,
            steps_per_epoch=steps_per_epoch,
            pct_start=scheduler_params.get('pct_start', 0.3)
        )
    else:
        raise ValueError(f"Unknown scheduler: {scheduler_name}")
    
    return scheduler


class WarmupScheduler:
    def __init__(
        self,
        optimizer: torch.optim.Optimizer,
        warmup_epochs: int,
        base_scheduler: torch.optim.lr_scheduler._LRScheduler
    ):
        self.optimizer = optimizer
        self.warmup_epochs = warmup_epochs
        self.base_scheduler = base_scheduler
        self.current_epoch = 0
        self.base_lr = optimizer.param_groups[0]['lr']
    
    def step(self):
        if self.current_epoch < self.warmup_epochs:
            lr = self.base_lr * (self.current_epoch + 1) / self.warmup_epochs
            for param_group in self.optimizer.param_groups:
                param_group['lr'] = lr
        else:
            self.base_scheduler.step()
        
        self.current_epoch += 1
    
    def get_lr(self) -> float:
        return self.optimizer.param_groups[0]['lr']


def get_lr(optimizer: torch.optim.Optimizer) -> float:
    return optimizer.param_groups[0]['lr']


def set_lr(optimizer: torch.optim.Optimizer, lr: float):
    for param_group in optimizer.param_groups:
        param_group['lr'] = lr


def count_parameters(model: nn.Module) -> Dict[str, int]:
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    non_trainable_params = total_params - trainable_params
    
    return {
        'total': total_params,
        'trainable': trainable_params,
        'non_trainable': non_trainable_params
    }
