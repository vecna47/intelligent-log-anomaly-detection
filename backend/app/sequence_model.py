from __future__ import annotations

import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


class LSTMSequenceAutoencoder(nn.Module):
    """Reconstructs normal sequences; high reconstruction error indicates novelty."""

    def __init__(self, input_size: int, hidden_size: int = 32) -> None:
        super().__init__()
        self.encoder = nn.LSTM(input_size, hidden_size, batch_first=True)
        self.decoder = nn.LSTM(hidden_size, hidden_size, batch_first=True)
        self.output = nn.Linear(hidden_size, input_size)

    def forward(self, sequences: torch.Tensor) -> torch.Tensor:
        _, (hidden, cell) = self.encoder(sequences)
        repeated = hidden[-1].unsqueeze(1).expand(-1, sequences.size(1), -1)
        decoded, _ = self.decoder(repeated, (hidden, cell))
        return self.output(decoded)


def train_autoencoder(
    sequences: torch.Tensor,
    epochs: int = 20,
    batch_size: int = 64,
    learning_rate: float = 1e-3,
) -> tuple[LSTMSequenceAutoencoder, float]:
    if sequences.ndim != 3 or sequences.size(0) < 2:
        raise ValueError("Training data must have shape (samples, timesteps, features) with at least two samples.")
    if epochs < 1:
        raise ValueError("epochs must be positive.")

    model = LSTMSequenceAutoencoder(input_size=sequences.size(2))
    loader = DataLoader(TensorDataset(sequences.float()), batch_size=batch_size, shuffle=True)
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    loss_fn = nn.MSELoss()
    model.train()
    for _ in range(epochs):
        for (batch,) in loader:
            optimizer.zero_grad()
            loss = loss_fn(model(batch), batch)
            loss.backward()
            optimizer.step()

    errors = score_sequences(model, sequences)
    threshold = float(torch.quantile(errors, 0.99).item())
    return model.eval(), threshold


@torch.no_grad()
def score_sequences(model: LSTMSequenceAutoencoder, sequences: torch.Tensor) -> torch.Tensor:
    model.eval()
    reconstructed = model(sequences.float())
    return torch.mean((reconstructed - sequences.float()) ** 2, dim=(1, 2))
