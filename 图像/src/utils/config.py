import yaml
import os
from typing import Dict, Any
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class DataConfig:
    dataset: str = "cifar10"
    data_dir: str = "./data"
    image_size: int = 32
    batch_size: int = 64
    num_workers: int = 2
    val_ratio: float = 0.1
    seed: int = 42
    download: bool = True
    max_train_samples: int = 0
    max_val_samples: int = 0
    max_test_samples: int = 0


@dataclass
class ModelConfig:
    num_classes: int = 10
    width_mult: float = 1.0
    pretrained: bool = False
    dropout_rate: float = 0.2


@dataclass
class TrainingConfig:
    epochs: int = 100
    optimizer: str = "AdamW"
    learning_rate: float = 0.001
    weight_decay: float = 0.0001
    momentum: float = 0.9
    scheduler: str = "CosineAnnealingLR"
    scheduler_params: Dict[str, Any] = field(default_factory=dict)
    early_stopping: bool = True
    patience: int = 10
    gradient_clip: float = 1.0


@dataclass
class AugmentationConfig:
    random_crop: bool = True
    random_flip: bool = True
    color_jitter: bool = True
    jitter_params: Dict[str, float] = field(default_factory=dict)
    rotation: int = 15
    random_erasing: bool = False


@dataclass
class RegularizationConfig:
    dropout: float = 0.2
    label_smoothing: float = 0.0


@dataclass
class OutputConfig:
    save_dir: str = "./outputs"
    log_interval: int = 10
    save_interval: int = 5
    experiment_name: str = "mobilenetv2_baseline"


@dataclass
class Config:
    data: DataConfig = field(default_factory=DataConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    training: TrainingConfig = field(default_factory=TrainingConfig)
    augmentation: AugmentationConfig = field(default_factory=AugmentationConfig)
    regularization: RegularizationConfig = field(default_factory=RegularizationConfig)
    output: OutputConfig = field(default_factory=OutputConfig)

    @classmethod
    def from_yaml(cls, yaml_path: str) -> 'Config':
        with open(yaml_path, 'r', encoding='utf-8') as f:
            config_dict = yaml.safe_load(f)
        
        config = cls()
        
        if 'data' in config_dict:
            config.data = DataConfig(**config_dict['data'])
        if 'model' in config_dict:
            config.model = ModelConfig(**config_dict['model'])
        if 'training' in config_dict:
            config.training = TrainingConfig(**config_dict['training'])
        if 'augmentation' in config_dict:
            config.augmentation = AugmentationConfig(**config_dict['augmentation'])
        if 'regularization' in config_dict:
            config.regularization = RegularizationConfig(**config_dict['regularization'])
        if 'output' in config_dict:
            config.output = OutputConfig(**config_dict['output'])
        
        return config

    def to_dict(self) -> Dict[str, Any]:
        return {
            'data': self.data.__dict__,
            'model': self.model.__dict__,
            'training': self.training.__dict__,
            'augmentation': self.augmentation.__dict__,
            'regularization': self.regularization.__dict__,
            'output': self.output.__dict__
        }

    def save_yaml(self, save_path: str):
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        with open(save_path, 'w', encoding='utf-8') as f:
            yaml.dump(self.to_dict(), f, default_flow_style=False, allow_unicode=True)


def load_config(config_path: str = None) -> Config:
    if config_path and os.path.exists(config_path):
        return Config.from_yaml(config_path)
    return Config()


def get_default_config() -> Config:
    return Config()
