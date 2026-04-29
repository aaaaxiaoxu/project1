import argparse
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np
import torch
from torchvision import datasets

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.utils.config import load_config


COLORS = {
    'blue': '#2563eb',
    'green': '#059669',
    'amber': '#d97706',
    'purple': '#7c3aed',
    'red': '#dc2626',
    'gray': '#475569',
    'light': '#f8fafc',
    'line': '#334155'
}


def configure_matplotlib():
    plt.rcParams['font.sans-serif'] = [
        'Arial Unicode MS',
        'PingFang SC',
        'Heiti SC',
        'SimHei',
        'DejaVu Sans'
    ]
    plt.rcParams['axes.unicode_minus'] = False


def ensure_dir(path: str) -> str:
    Path(path).mkdir(parents=True, exist_ok=True)
    return path


def add_box(ax, x, y, w, h, text, color=COLORS['blue'], fontsize=11):
    box = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle='round,pad=0.02,rounding_size=0.04',
        linewidth=1.5,
        edgecolor=color,
        facecolor='white'
    )
    ax.add_patch(box)
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        ha='center',
        va='center',
        fontsize=fontsize,
        color='#0f172a'
    )


def add_arrow(ax, start, end):
    arrow = FancyArrowPatch(
        start,
        end,
        arrowstyle='->',
        mutation_scale=16,
        linewidth=1.6,
        color=COLORS['line']
    )
    ax.add_patch(arrow)


def save_diagram(fig, save_path):
    fig.savefig(save_path, dpi=180, bbox_inches='tight')
    plt.close(fig)


def plot_system_flowchart(save_path: str):
    fig, ax = plt.subplots(figsize=(13, 3.8))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 3)
    ax.axis('off')

    nodes = [
        ('Image Data', COLORS['blue']),
        ('Preprocessing', COLORS['green']),
        ('MobileNetV2', COLORS['purple']),
        ('Training', COLORS['amber']),
        ('Validation', COLORS['blue']),
        ('Testing', COLORS['green']),
        ('Single Image\nPrediction', COLORS['red'])
    ]
    x = 0.25
    for idx, (text, color) in enumerate(nodes):
        add_box(ax, x, 1.1, 1.55, 0.8, text, color)
        if idx < len(nodes) - 1:
            add_arrow(ax, (x + 1.55, 1.5), (x + 1.9, 1.5))
        x += 1.9

    ax.set_title('System Workflow for MobileNetV2 Image Classification', fontsize=15, pad=14)
    save_diagram(fig, save_path)


def plot_module_diagram(save_path: str):
    fig, ax = plt.subplots(figsize=(12, 5.5))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6)
    ax.axis('off')

    modules = [
        ('Data Loading\nsrc/data/dataset.py', 0.6, 3.8, COLORS['blue']),
        ('Data Augmentation\nsrc/data/transforms.py', 3.35, 3.8, COLORS['green']),
        ('Model Building\nsrc/models', 6.1, 3.8, COLORS['purple']),
        ('Training\nsrc/training', 8.85, 3.8, COLORS['amber']),
        ('Evaluation\nsrc/evaluation', 2.0, 1.45, COLORS['red']),
        ('Inference\nsrc/inference', 5.0, 1.45, COLORS['blue']),
        ('Visualization\nsrc/utils/visualization.py', 8.0, 1.45, COLORS['green'])
    ]

    for text, x, y, color in modules:
        add_box(ax, x, y, 2.45, 1.0, text, color, fontsize=10)

    arrows = [
        ((3.05, 4.3), (3.35, 4.3)),
        ((5.8, 4.3), (6.1, 4.3)),
        ((8.55, 4.3), (8.85, 4.3)),
        ((10.05, 3.8), (3.25, 2.45)),
        ((7.3, 3.8), (6.25, 2.45)),
        ((3.2, 1.95), (5.0, 1.95)),
        ((7.45, 1.95), (8.0, 1.95))
    ]
    for start, end in arrows:
        add_arrow(ax, start, end)

    ax.set_title('Project Function Modules and Code Mapping', fontsize=15, pad=12)
    save_diagram(fig, save_path)


def plot_preprocessing_pipeline(save_path: str):
    fig, ax = plt.subplots(figsize=(12, 4.3))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4)
    ax.axis('off')

    nodes = [
        ('Raw CIFAR-10\n32x32 RGB', COLORS['blue']),
        ('Random Crop\nPadding=4', COLORS['green']),
        ('Horizontal Flip\np=0.5', COLORS['green']),
        ('Color Jitter\nOptional', COLORS['amber']),
        ('ToTensor +\nNormalize', COLORS['purple']),
        ('DataLoader\nBatch', COLORS['red'])
    ]
    x = 0.45
    for idx, (text, color) in enumerate(nodes):
        add_box(ax, x, 1.35, 1.55, 1.0, text, color, fontsize=10)
        if idx < len(nodes) - 1:
            add_arrow(ax, (x + 1.55, 1.85), (x + 1.9, 1.85))
        x += 1.9

    ax.set_title('CIFAR-10 Data Preprocessing Pipeline', fontsize=15, pad=12)
    save_diagram(fig, save_path)


def plot_mobilenetv2_architecture(save_path: str):
    fig, ax = plt.subplots(figsize=(14, 5.2))
    ax.set_xlim(0, 15)
    ax.set_ylim(0, 5)
    ax.axis('off')

    stages = [
        ('Input\n32x32x3', COLORS['gray']),
        ('Conv 3x3\ns=2', COLORS['blue']),
        ('Bottleneck\n16, n=1', COLORS['purple']),
        ('Bottleneck\n24, n=2', COLORS['purple']),
        ('Bottleneck\n32, n=3', COLORS['purple']),
        ('Bottleneck\n64/96/160/320', COLORS['purple']),
        ('Conv 1x1\n1280', COLORS['blue']),
        ('Global Avg\nPooling', COLORS['green']),
        ('Dropout +\nClassifier', COLORS['red'])
    ]

    x = 0.25
    widths = [1.15, 1.15, 1.3, 1.3, 1.3, 2.0, 1.25, 1.25, 1.4]
    for idx, ((text, color), width) in enumerate(zip(stages, widths)):
        add_box(ax, x, 2.0, width, 0.9, text, color, fontsize=9)
        if idx < len(stages) - 1:
            add_arrow(ax, (x + width, 2.45), (x + width + 0.25, 2.45))
        x += width + 0.3

    ax.text(
        7,
        1.05,
        'Core idea: inverted residual blocks + depthwise separable convolution + linear bottleneck',
        ha='center',
        va='center',
        fontsize=11,
        color='#334155'
    )
    ax.set_title('MobileNetV2 Network Architecture for CIFAR-10', fontsize=15, pad=12)
    save_diagram(fig, save_path)


def plot_inverted_residual_block(save_path: str):
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 5)
    ax.axis('off')

    blocks = [
        ('Input\nC channels', COLORS['gray']),
        ('1x1 Conv\nExpansion', COLORS['blue']),
        ('3x3 Depthwise\nConv', COLORS['green']),
        ('1x1 Conv\nLinear Projection', COLORS['purple']),
        ('Output\nC channels', COLORS['gray'])
    ]
    x = 0.55
    for idx, (text, color) in enumerate(blocks):
        add_box(ax, x, 2.4, 1.65, 0.9, text, color, fontsize=10)
        if idx < len(blocks) - 1:
            add_arrow(ax, (x + 1.65, 2.85), (x + 1.95, 2.85))
        x += 1.95

    add_arrow(ax, (1.38, 2.35), (8.85, 2.35))
    ax.text(5.15, 2.05, 'Shortcut when stride=1 and input channels=output channels', ha='center', fontsize=10)
    ax.set_title('Inverted Residual Block Structure', fontsize=15, pad=12)
    save_diagram(fig, save_path)


def plot_evaluation_outputs(save_path: str):
    fig, ax = plt.subplots(figsize=(11.5, 4.8))
    ax.set_xlim(0, 11.5)
    ax.set_ylim(0, 5)
    ax.axis('off')

    add_box(ax, 0.4, 2.1, 1.9, 0.9, 'Best Model\nCheckpoint', COLORS['purple'])
    add_arrow(ax, (2.3, 2.55), (3.0, 2.55))
    add_box(ax, 3.0, 2.1, 1.8, 0.9, 'Test Set\nInference', COLORS['blue'])
    outputs = [
        ('Metrics\nAccuracy/F1', 6.0, 3.55, COLORS['green']),
        ('Confusion\nMatrix', 8.4, 3.55, COLORS['red']),
        ('Per-Class\nAccuracy', 6.0, 1.1, COLORS['amber']),
        ('Prediction\nExamples', 8.4, 1.1, COLORS['blue'])
    ]
    for text, x, y, color in outputs:
        add_arrow(ax, (4.8, 2.55), (x, y + 0.45))
        add_box(ax, x, y, 1.8, 0.9, text, color, fontsize=10)

    ax.set_title('Evaluation and Visualization Outputs', fontsize=15, pad=12)
    save_diagram(fig, save_path)


def load_cifar10(config):
    return (
        datasets.CIFAR10(root=config.data.data_dir, train=True, download=config.data.download),
        datasets.CIFAR10(root=config.data.data_dir, train=False, download=config.data.download)
    )


def plot_cifar10_overview(train_dataset, save_path: str):
    class_names = train_dataset.classes
    targets = np.array(train_dataset.targets)

    fig, axes = plt.subplots(2, 5, figsize=(12, 5))
    axes = axes.flatten()
    for class_idx, class_name in enumerate(class_names):
        image_idx = int(np.where(targets == class_idx)[0][0])
        image, _ = train_dataset[image_idx]
        axes[class_idx].imshow(image)
        axes[class_idx].set_title(class_name, fontsize=11)
        axes[class_idx].axis('off')

    fig.suptitle('CIFAR-10 Sample Overview: One Image per Class', fontsize=15)
    plt.tight_layout()
    fig.savefig(save_path, dpi=180, bbox_inches='tight')
    plt.close(fig)


def plot_cifar10_samples_per_class(train_dataset, save_path: str, samples_per_class: int = 5):
    class_names = train_dataset.classes
    targets = np.array(train_dataset.targets)

    fig, axes = plt.subplots(len(class_names), samples_per_class, figsize=(samples_per_class * 2.1, 16))
    for class_idx, class_name in enumerate(class_names):
        image_indices = np.where(targets == class_idx)[0][:samples_per_class]
        for col, image_idx in enumerate(image_indices):
            image, _ = train_dataset[int(image_idx)]
            axes[class_idx, col].imshow(image)
            axes[class_idx, col].axis('off')
            if col == 0:
                axes[class_idx, col].set_ylabel(class_name, fontsize=10)

    fig.suptitle('CIFAR-10 Samples: Five Images per Class', fontsize=15)
    plt.tight_layout()
    fig.savefig(save_path, dpi=180, bbox_inches='tight')
    plt.close(fig)


def plot_class_distribution(train_dataset, test_dataset, config, save_path: str):
    train_targets = np.array(train_dataset.targets)
    test_targets = np.array(test_dataset.targets)
    class_names = train_dataset.classes

    generator = torch.Generator().manual_seed(config.data.seed)
    shuffled_indices = torch.randperm(len(train_targets), generator=generator).numpy()
    val_size = int(len(train_targets) * config.data.val_ratio)
    val_indices = shuffled_indices[:val_size]
    train_indices = shuffled_indices[val_size:]

    train_counts = np.bincount(train_targets[train_indices], minlength=len(class_names))
    val_counts = np.bincount(train_targets[val_indices], minlength=len(class_names))
    test_counts = np.bincount(test_targets, minlength=len(class_names))

    x = np.arange(len(class_names))
    width = 0.26

    fig, ax = plt.subplots(figsize=(13, 6))
    ax.bar(x - width, train_counts, width, label='Train', color=COLORS['blue'])
    ax.bar(x, val_counts, width, label='Validation', color=COLORS['amber'])
    ax.bar(x + width, test_counts, width, label='Test', color=COLORS['green'])
    ax.set_xticks(x)
    ax.set_xticklabels(class_names, rotation=35, ha='right')
    ax.set_ylabel('Number of Images')
    ax.set_title('CIFAR-10 Class Distribution after Train/Validation Split')
    ax.grid(True, axis='y', alpha=0.25)
    ax.legend()
    plt.tight_layout()
    fig.savefig(save_path, dpi=180, bbox_inches='tight')
    plt.close(fig)


def generate_all(config_path: str, output_dir: str = None):
    configure_matplotlib()
    config = load_config(config_path)
    save_dir = output_dir or os.path.join(
        config.output.save_dir,
        config.output.experiment_name,
        'figures'
    )
    save_dir = ensure_dir(save_dir)

    plot_system_flowchart(os.path.join(save_dir, '01_system_flowchart.png'))
    plot_module_diagram(os.path.join(save_dir, '02_module_diagram.png'))
    plot_preprocessing_pipeline(os.path.join(save_dir, '03_preprocessing_pipeline.png'))
    plot_mobilenetv2_architecture(os.path.join(save_dir, '04_mobilenetv2_architecture.png'))
    plot_inverted_residual_block(os.path.join(save_dir, '05_inverted_residual_block.png'))
    plot_evaluation_outputs(os.path.join(save_dir, '06_evaluation_outputs.png'))

    if config.data.dataset.lower() == 'cifar10':
        train_dataset, test_dataset = load_cifar10(config)
        plot_cifar10_overview(train_dataset, os.path.join(save_dir, '07_cifar10_sample_overview.png'))
        plot_cifar10_samples_per_class(train_dataset, os.path.join(save_dir, '08_cifar10_samples_per_class.png'))
        plot_class_distribution(train_dataset, test_dataset, config, os.path.join(save_dir, '09_class_distribution.png'))

    print(f"Figures saved to: {save_dir}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate thesis figures for MobileNetV2 CIFAR-10 project')
    parser.add_argument(
        '--config',
        type=str,
        default='config/default_config.yaml',
        help='Path to config file'
    )
    parser.add_argument(
        '--output_dir',
        type=str,
        default=None,
        help='Directory to save generated figures'
    )
    args = parser.parse_args()
    generate_all(args.config, args.output_dir)
