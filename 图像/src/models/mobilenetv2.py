import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import List, Optional


class InvertedResidual(nn.Module):
    def __init__(
        self,
        inp: int,
        oup: int,
        stride: int,
        expand_ratio: int
    ):
        super(InvertedResidual, self).__init__()
        self.stride = stride
        self.use_res_connect = self.stride == 1 and inp == oup
        
        hidden_dim = int(inp * expand_ratio)
        
        layers = []
        
        if expand_ratio != 1:
            layers.extend([
                nn.Conv2d(inp, hidden_dim, 1, 1, 0, bias=False),
                nn.BatchNorm2d(hidden_dim),
                nn.ReLU6(inplace=True),
            ])
        
        layers.extend([
            nn.Conv2d(
                hidden_dim, hidden_dim, 3, stride, 1,
                groups=hidden_dim, bias=False
            ),
            nn.BatchNorm2d(hidden_dim),
            nn.ReLU6(inplace=True),
            nn.Conv2d(hidden_dim, oup, 1, 1, 0, bias=False),
            nn.BatchNorm2d(oup),
        ])
        
        self.conv = nn.Sequential(*layers)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if self.use_res_connect:
            return x + self.conv(x)
        else:
            return self.conv(x)


class MobileNetV2(nn.Module):
    def __init__(
        self,
        num_classes: int = 1000,
        width_mult: float = 1.0,
        dropout_rate: float = 0.2,
        pretrained: bool = False
    ):
        super(MobileNetV2, self).__init__()
        
        self.num_classes = num_classes
        self.width_mult = width_mult
        
        input_channel = 32
        last_channel = 1280
        
        inverted_residual_setting = [
            # t, c, n, s
            [1, 16, 1, 1],
            [6, 24, 2, 2],
            [6, 32, 3, 2],
            [6, 64, 4, 2],
            [6, 96, 3, 1],
            [6, 160, 3, 2],
            [6, 320, 1, 1],
        ]
        
        input_channel = self._make_divisible(input_channel * width_mult, 8)
        self.last_channel = self._make_divisible(last_channel * max(1.0, width_mult), 8)
        
        features = [nn.Sequential(
            nn.Conv2d(3, input_channel, 3, 2, 1, bias=False),
            nn.BatchNorm2d(input_channel),
            nn.ReLU6(inplace=True),
        )]
        
        for t, c, n, s in inverted_residual_setting:
            output_channel = self._make_divisible(c * width_mult, 8)
            for i in range(n):
                stride = s if i == 0 else 1
                features.append(
                    InvertedResidual(
                        input_channel, output_channel,
                        stride, expand_ratio=t
                    )
                )
                input_channel = output_channel
        
        features.extend([
            nn.Conv2d(input_channel, self.last_channel, 1, 1, 0, bias=False),
            nn.BatchNorm2d(self.last_channel),
            nn.ReLU6(inplace=True),
        ])
        
        self.features = nn.Sequential(*features)
        
        self.avgpool = nn.AdaptiveAvgPool2d((1, 1))
        
        classifier = [
            nn.Dropout(dropout_rate),
            nn.Linear(self.last_channel, num_classes),
        ]
        self.classifier = nn.Sequential(*classifier)
        
        self._initialize_weights()
        
        if pretrained:
            self._load_pretrained_weights()
    
    def _make_divisible(self, v: float, divisor: int = 8, min_value: Optional[int] = None):
        if min_value is None:
            min_value = divisor
        new_v = max(min_value, int(v + divisor / 2) // divisor * divisor)
        if new_v < 0.9 * v:
            new_v += divisor
        return new_v
    
    def _initialize_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, mode='fan_out')
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
            elif isinstance(m, nn.BatchNorm2d):
                nn.init.ones_(m.weight)
                nn.init.zeros_(m.bias)
            elif isinstance(m, nn.Linear):
                nn.init.normal_(m.weight, 0, 0.01)
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
    
    def _load_pretrained_weights(self):
        try:
            from torchvision.models import MobileNet_V2_Weights, mobilenet_v2
        except ImportError as exc:
            raise ImportError("torchvision is required for pretrained MobileNetV2 weights") from exc

        weights = MobileNet_V2_Weights.DEFAULT
        pretrained_model = mobilenet_v2(weights=weights)
        pretrained_state = pretrained_model.state_dict()
        current_state = self.state_dict()

        compatible_state = {
            key: value
            for key, value in pretrained_state.items()
            if key in current_state and current_state[key].shape == value.shape
        }
        current_state.update(compatible_state)
        self.load_state_dict(current_state)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.features(x)
        x = self.avgpool(x)
        x = torch.flatten(x, 1)
        x = self.classifier(x)
        return x
    
    def get_model_info(self) -> dict:
        total_params = sum(p.numel() for p in self.parameters())
        trainable_params = sum(p.numel() for p in self.parameters() if p.requires_grad)
        
        return {
            'total_params': total_params,
            'trainable_params': trainable_params,
            'num_classes': self.num_classes,
            'width_mult': self.width_mult,
            'last_channel': self.last_channel
        }
    
    def get_feature_maps(self, x: torch.Tensor) -> torch.Tensor:
        return self.features(x)


def mobilenetv2(
    num_classes: int = 1000,
    width_mult: float = 1.0,
    dropout_rate: float = 0.2,
    pretrained: bool = False
) -> MobileNetV2:
    return MobileNetV2(
        num_classes=num_classes,
        width_mult=width_mult,
        dropout_rate=dropout_rate,
        pretrained=pretrained
    )
