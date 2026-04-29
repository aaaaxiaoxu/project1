import os
import sys
import argparse
import json
import random
import numpy as np
import torch

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.models.mobilenetv2 import mobilenetv2
from src.data.dataset import create_data_loaders
from src.training.trainer import Trainer
from src.utils.config import load_config
from src.utils.logger import setup_logger
from src.utils.visualization import plot_training_curves, plot_learning_rate


def set_seed(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def main(args):
    config = load_config(args.config)
    set_seed(config.data.seed)
    
    save_dir = os.path.join(config.output.save_dir, config.output.experiment_name)
    os.makedirs(save_dir, exist_ok=True)
    config.save_yaml(os.path.join(save_dir, 'resolved_config.yaml'))
    
    logger = setup_logger(
        log_dir=os.path.join(save_dir, 'logs'),
        name='train'
    )
    
    logger.info(f"Configuration: {config.to_dict()}")
    
    logger.info("Creating data loaders...")
    train_loader, val_loader, test_loader, class_names = create_data_loaders(
        data_dir=config.data.data_dir,
        batch_size=config.data.batch_size,
        num_workers=config.data.num_workers,
        image_size=config.data.image_size,
        augmentation_config=config.augmentation.__dict__,
        dataset_name=config.data.dataset,
        val_ratio=config.data.val_ratio,
        seed=config.data.seed,
        download=config.data.download,
        max_train_samples=config.data.max_train_samples,
        max_val_samples=config.data.max_val_samples,
        max_test_samples=config.data.max_test_samples
    )
    config.model.num_classes = len(class_names)
    with open(os.path.join(save_dir, 'classes.json'), 'w', encoding='utf-8') as f:
        json.dump(class_names, f, ensure_ascii=False, indent=2)
    config.save_yaml(os.path.join(save_dir, 'resolved_config.yaml'))
    
    logger.info(f"Number of classes: {len(class_names)}")
    logger.info(f"Class names: {class_names}")
    logger.info(f"Training samples: {len(train_loader.dataset)}")
    logger.info(f"Validation samples: {len(val_loader.dataset)}")
    logger.info(f"Test samples: {len(test_loader.dataset)}")
    
    logger.info("Creating model...")
    model = mobilenetv2(
        num_classes=len(class_names),
        width_mult=config.model.width_mult,
        dropout_rate=config.model.dropout_rate,
        pretrained=config.model.pretrained
    )
    
    logger.info("Initializing trainer...")
    trainer = Trainer(
        model=model,
        train_loader=train_loader,
        val_loader=val_loader,
        config=config,
        logger=logger
    )
    
    if args.resume:
        logger.info(f"Resuming from checkpoint: {args.resume}")
        trainer.load_checkpoint(args.resume)
    
    logger.info("Starting training...")
    history = trainer.train(config.training.epochs)
    
    logger.info("Plotting training curves...")
    plot_training_curves(
        train_losses=history['train_losses'],
        val_losses=history['val_losses'],
        train_accs=history['train_accs'],
        val_accs=history['val_accs'],
        save_path=os.path.join(save_dir, 'training_curves.png')
    )
    
    plot_learning_rate(
        learning_rates=history['learning_rates'],
        save_path=os.path.join(save_dir, 'learning_rate.png')
    )
    
    logger.info("Training completed!")
    logger.info(f"Best accuracy: {history['best_acc']:.2f}%")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Train MobileNetV2')
    parser.add_argument(
        '--config',
        type=str,
        default='config/default_config.yaml',
        help='Path to config file'
    )
    parser.add_argument(
        '--resume',
        type=str,
        default=None,
        help='Path to checkpoint to resume from'
    )
    
    args = parser.parse_args()
    main(args)
