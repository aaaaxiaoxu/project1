import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.metrics import confusion_matrix
from pathlib import Path
from typing import List, Optional, Dict
import torch


def denormalize_image(
    image: torch.Tensor,
    mean: List[float],
    std: List[float]
) -> np.ndarray:
    img = image.detach().cpu().clone()
    mean_tensor = torch.tensor(mean).view(3, 1, 1)
    std_tensor = torch.tensor(std).view(3, 1, 1)
    img = img * std_tensor + mean_tensor
    img = img.clamp(0, 1)
    return img.numpy().transpose(1, 2, 0)


def plot_training_curves(
    train_losses: List[float],
    val_losses: List[float],
    train_accs: List[float],
    val_accs: List[float],
    save_path: str
):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    epochs = range(1, len(train_losses) + 1)
    
    axes[0].plot(epochs, train_losses, 'b-', label='Train Loss', linewidth=2)
    axes[0].plot(epochs, val_losses, 'r-', label='Val Loss', linewidth=2)
    axes[0].set_xlabel('Epoch', fontsize=12)
    axes[0].set_ylabel('Loss', fontsize=12)
    axes[0].set_title('Training and Validation Loss', fontsize=14)
    axes[0].legend(fontsize=10)
    axes[0].grid(True, alpha=0.3)
    
    axes[1].plot(epochs, train_accs, 'b-', label='Train Acc', linewidth=2)
    axes[1].plot(epochs, val_accs, 'r-', label='Val Acc', linewidth=2)
    axes[1].set_xlabel('Epoch', fontsize=12)
    axes[1].set_ylabel('Accuracy (%)', fontsize=12)
    axes[1].set_title('Training and Validation Accuracy', fontsize=14)
    axes[1].legend(fontsize=10)
    axes[1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()


def plot_confusion_matrix(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    class_names: List[str],
    save_path: str,
    normalize: bool = True
):
    cm = confusion_matrix(y_true, y_pred)
    
    if normalize:
        cm = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis]
        fmt = '.2f'
        title = 'Normalized Confusion Matrix'
    else:
        fmt = 'd'
        title = 'Confusion Matrix'
    
    plt.figure(figsize=(12, 10))
    sns.heatmap(
        cm, annot=True, fmt=fmt, cmap='Blues',
        xticklabels=class_names, yticklabels=class_names,
        cbar_kws={'shrink': 0.8}
    )
    plt.title(title, fontsize=16)
    plt.xlabel('Predicted Label', fontsize=12)
    plt.ylabel('True Label', fontsize=12)
    plt.xticks(rotation=45, ha='right')
    plt.yticks(rotation=0)
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()


def plot_per_class_accuracy(
    accuracies: Dict[str, float],
    save_path: str
):
    classes = list(accuracies.keys())
    accs = list(accuracies.values())
    
    plt.figure(figsize=(12, 6))
    bars = plt.bar(range(len(classes)), accs, color='steelblue', alpha=0.8)
    
    for bar, acc in zip(bars, accs):
        plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                f'{acc:.1f}%', ha='center', va='bottom', fontsize=9)
    
    plt.xlabel('Class', fontsize=12)
    plt.ylabel('Accuracy (%)', fontsize=12)
    plt.title('Per-Class Accuracy', fontsize=14)
    plt.xticks(range(len(classes)), classes, rotation=45, ha='right')
    plt.ylim(0, 105)
    plt.grid(True, alpha=0.3, axis='y')
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()


def plot_learning_rate(
    learning_rates: List[float],
    save_path: str
):
    plt.figure(figsize=(10, 5))
    plt.plot(range(1, len(learning_rates) + 1), learning_rates, 'b-', linewidth=2)
    plt.xlabel('Epoch', fontsize=12)
    plt.ylabel('Learning Rate', fontsize=12)
    plt.title('Learning Rate Schedule', fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()


def visualize_predictions(
    images: torch.Tensor,
    true_labels: List[int],
    pred_labels: List[int],
    class_names: List[str],
    save_path: str,
    num_images: int = 16,
    mean: Optional[List[float]] = None,
    std: Optional[List[float]] = None,
    title: str = 'Prediction Examples'
):
    num_images = min(num_images, len(images))
    mean = mean or [0.4914, 0.4822, 0.4465]
    std = std or [0.2470, 0.2435, 0.2616]
    rows = int(np.ceil(np.sqrt(num_images)))
    cols = int(np.ceil(num_images / rows))
    
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 3, rows * 3))
    axes = axes.flatten() if num_images > 1 else [axes]
    
    for idx in range(num_images):
        img = denormalize_image(images[idx], mean, std)
        
        axes[idx].imshow(img)
        true_name = class_names[true_labels[idx]]
        pred_name = class_names[pred_labels[idx]]
        
        color = 'green' if true_labels[idx] == pred_labels[idx] else 'red'
        axes[idx].set_title(f'T: {true_name}\nP: {pred_name}', 
                           fontsize=9, color=color)
        axes[idx].axis('off')
    
    for idx in range(num_images, len(axes)):
        axes[idx].axis('off')
    
    fig.suptitle(title, fontsize=16)
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()


def plot_metrics_summary(metrics: Dict[str, float], save_path: str):
    metric_names = ['accuracy', 'precision', 'recall', 'f1_score']
    display_names = ['Accuracy', 'Precision', 'Recall', 'F1-Score']
    values = [metrics[name] for name in metric_names]

    plt.figure(figsize=(9, 5))
    bars = plt.bar(display_names, values, color=['#2563eb', '#059669', '#d97706', '#7c3aed'])

    for bar, value in zip(bars, values):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            min(value + 1.0, 103),
            f'{value:.2f}%',
            ha='center',
            va='bottom',
            fontsize=10
        )

    plt.ylabel('Score (%)', fontsize=12)
    plt.title('Evaluation Metrics Summary', fontsize=14)
    plt.ylim(0, 105)
    plt.grid(True, alpha=0.25, axis='y')
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
