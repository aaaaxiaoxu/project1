import argparse
import csv
import json
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import yaml


EXPERIMENTS = {
    'baseline_adamw': {
        'training': {
            'optimizer': 'AdamW',
            'learning_rate': 0.001,
            'weight_decay': 0.0001
        },
        'regularization': {
            'label_smoothing': 0.0
        },
        'augmentation': {
            'random_erasing': False
        },
        'data': {
            'batch_size': 64
        }
    },
    'batch32_adamw': {
        'data': {
            'batch_size': 32
        }
    },
    'sgd_momentum': {
        'training': {
            'optimizer': 'SGD',
            'learning_rate': 0.05,
            'momentum': 0.9,
            'weight_decay': 0.0005
        }
    },
    'label_smoothing': {
        'regularization': {
            'label_smoothing': 0.1
        }
    },
    'random_erasing': {
        'augmentation': {
            'random_erasing': True
        }
    }
}


def deep_update(base: dict, overrides: dict) -> dict:
    result = deepcopy(base)
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_update(result[key], value)
        else:
            result[key] = value
    return result


def load_yaml(path: str) -> dict:
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def save_yaml(data: dict, path: str):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)


def run_command(command: list):
    print('Running:', ' '.join(command))
    subprocess.run(command, check=True)


def build_config(base_config: dict, name: str, overrides: dict, smoke: bool, epochs: int = None) -> dict:
    config = deep_update(base_config, overrides)
    experiment_name = f"smoke_{name}" if smoke else name
    config['output']['experiment_name'] = experiment_name

    if epochs is not None:
        config['training']['epochs'] = epochs
        config['training']['scheduler_params']['T_max'] = epochs

    if smoke:
        config['training']['epochs'] = 1
        config['output']['save_interval'] = 1
        config['data']['num_workers'] = 0
        config['data']['batch_size'] = min(config['data'].get('batch_size', 64), 32)
        config['data']['max_train_samples'] = 128
        config['data']['max_val_samples'] = 64
        config['data']['max_test_samples'] = 64

    return config


def read_metrics(metrics_path: str) -> dict:
    with open(metrics_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def write_results_csv(results: list, save_path: str):
    Path(save_path).parent.mkdir(parents=True, exist_ok=True)
    fields = [
        'experiment',
        'accuracy',
        'precision',
        'recall',
        'f1_score',
        'avg_inference_time_ms',
        'total_parameters',
        'flops_formatted',
        'params_formatted'
    ]
    with open(save_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in results:
            writer.writerow({field: row.get(field, '') for field in fields})


def plot_experiment_comparison(results: list, save_path: str):
    if not results:
        return

    names = [item['experiment'] for item in results]
    accuracy = [float(item.get('accuracy', 0.0)) for item in results]
    f1_scores = [float(item.get('f1_score', 0.0)) for item in results]

    x = range(len(names))
    width = 0.35
    fig, ax = plt.subplots(figsize=(max(8, len(names) * 1.8), 5))
    ax.bar([i - width / 2 for i in x], accuracy, width, label='Accuracy', color='#2563eb')
    ax.bar([i + width / 2 for i in x], f1_scores, width, label='F1-Score', color='#059669')
    ax.set_xticks(list(x))
    ax.set_xticklabels(names, rotation=25, ha='right')
    ax.set_ylabel('Score (%)')
    ax.set_title('Experiment Comparison on CIFAR-10')
    ax.set_ylim(0, 105)
    ax.grid(True, axis='y', alpha=0.25)
    ax.legend()
    plt.tight_layout()
    fig.savefig(save_path, dpi=180, bbox_inches='tight')
    plt.close(fig)


def plot_results_table(results: list, save_path: str):
    if not results:
        return

    columns = [
        ('experiment', 'Experiment'),
        ('accuracy', 'Accuracy (%)'),
        ('precision', 'Precision (%)'),
        ('recall', 'Recall (%)'),
        ('f1_score', 'F1 (%)'),
        ('avg_inference_time_ms', 'Time (ms)'),
        ('flops_formatted', 'FLOPs'),
        ('params_formatted', 'Params')
    ]
    table_rows = []
    for item in results:
        row = []
        for key, _ in columns:
            value = item.get(key, '')
            if isinstance(value, float):
                row.append(f'{value:.2f}')
            else:
                row.append(str(value))
        table_rows.append(row)

    fig_height = 1.3 + len(table_rows) * 0.45
    fig, ax = plt.subplots(figsize=(13, fig_height))
    ax.axis('off')
    table = ax.table(
        cellText=table_rows,
        colLabels=[label for _, label in columns],
        cellLoc='center',
        loc='center'
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.35)

    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor('#cbd5e1')
        if row == 0:
            cell.set_text_props(weight='bold', color='white')
            cell.set_facecolor('#2563eb')
        elif row % 2 == 0:
            cell.set_facecolor('#f8fafc')

    ax.set_title('MobileNetV2 CIFAR-10 Experiment Results', fontsize=14, pad=16)
    plt.tight_layout()
    fig.savefig(save_path, dpi=180, bbox_inches='tight')
    plt.close(fig)


def main(args):
    base_config = load_yaml(args.config)
    selected_names = list(EXPERIMENTS.keys()) if args.experiments == 'all' else args.experiments.split(',')
    config_dir = Path(args.output_dir) / 'configs'
    results_dir = Path(args.output_dir)
    results = []

    for name in selected_names:
        if name not in EXPERIMENTS:
            raise ValueError(f"Unknown experiment: {name}. Available: {', '.join(EXPERIMENTS)}")

        config = build_config(base_config, name, EXPERIMENTS[name], args.smoke, args.epochs)
        config_path = config_dir / f"{config['output']['experiment_name']}.yaml"
        save_yaml(config, str(config_path))

        run_command([sys.executable, 'train.py', '--config', str(config_path)])

        model_path = (
            Path(config['output']['save_dir']) /
            config['output']['experiment_name'] /
            'models' /
            'best_model.pth'
        )
        run_command([sys.executable, 'evaluate.py', '--config', str(config_path), '--model_path', str(model_path)])

        metrics_path = (
            Path(config['output']['save_dir']) /
            config['output']['experiment_name'] /
            'metrics.json'
        )
        metrics = read_metrics(str(metrics_path))
        metrics['experiment'] = config['output']['experiment_name']
        results.append(metrics)

    write_results_csv(results, str(results_dir / 'results.csv'))
    plot_experiment_comparison(results, str(results_dir / 'experiment_comparison.png'))
    plot_results_table(results, str(results_dir / 'results_table.png'))
    print(f"Experiment summary saved to: {results_dir}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Run MobileNetV2 CIFAR-10 comparison experiments')
    parser.add_argument(
        '--config',
        type=str,
        default='config/default_config.yaml',
        help='Base config path'
    )
    parser.add_argument(
        '--experiments',
        type=str,
        default='all',
        help='Comma-separated experiment names, or all'
    )
    parser.add_argument(
        '--output_dir',
        type=str,
        default='outputs/experiment_summary',
        help='Directory for generated experiment configs and summary files'
    )
    parser.add_argument(
        '--smoke',
        action='store_true',
        help='Run tiny one-epoch experiments for pipeline testing'
    )
    parser.add_argument(
        '--epochs',
        type=int,
        default=None,
        help='Override training epochs for each selected experiment'
    )
    args = parser.parse_args()
    main(args)
