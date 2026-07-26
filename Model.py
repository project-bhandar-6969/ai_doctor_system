import torch
import torch.nn as nn


class SymptomClassifier(nn.Module):
    def __init__(self, input_dim: int, num_classes: int):
        super(SymptomClassifier, self).__init__()

        self.network = nn.Sequential(
            # Block 1
            nn.Linear(input_dim, 512),
            nn.BatchNorm1d(512),
            nn.GELU(),
            nn.Dropout(0.4),

            # Block 2
            nn.Linear(512, 256),
            nn.BatchNorm1d(256),
            nn.GELU(),
            nn.Dropout(0.3),

            # Block 3
            nn.Linear(256, 128),
            nn.BatchNorm1d(128),
            nn.GELU(),
            nn.Dropout(0.2),

            # Block 4
            nn.Linear(128, 64),
            nn.GELU(),

            # Output
            nn.Linear(64, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)