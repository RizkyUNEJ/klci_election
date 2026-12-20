"""MTGNN (Wu et al. 2020, "Connecting the Dots: Multivariate Time Series Forecasting with Graph
Neural Networks", KDD) in plain PyTorch, following the authors' reference design:

  graph learning layer  -> sparse directed adjacency from two node-embedding tables (top-k per row)
  dilated inception     -> temporal convolutions with kernels 2, 3, 6, 7 and a tanh/sigmoid gate
  mix-hop propagation   -> graph convolution over A and A^T with retain ratio alpha
  skip connections      -> summed into the output module

Input  x: [B, C_in, N, T]   (features, stocks, days)
Output  : [B, horizon, N]
graph_mode: 'learned' (MTGNN), 'fixed' (MTGNN with a given adjacency, e.g. the MST prior), or
            'none' (no graph convolution: the temporal part alone, the ablation).
"""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


class GraphConstructor(nn.Module):
    def __init__(self, n: int, k: int, dim: int, alpha: float = 3.0):
        super().__init__()
        self.emb1, self.emb2 = nn.Embedding(n, dim), nn.Embedding(n, dim)
        self.lin1, self.lin2 = nn.Linear(dim, dim), nn.Linear(dim, dim)
        self.k, self.alpha = k, alpha
        self.register_buffer("idx", torch.arange(n))

    def dense(self) -> torch.Tensor:
        """Adjacency before top-k sparsification (used for inspection)."""
        v1 = torch.tanh(self.alpha * self.lin1(self.emb1(self.idx)))
        v2 = torch.tanh(self.alpha * self.lin2(self.emb2(self.idx)))
        a = v1 @ v2.T - v2 @ v1.T  # antisymmetric: one direction per pair survives the ReLU
        return F.relu(torch.tanh(self.alpha * a))

    def forward(self) -> torch.Tensor:
        adj = self.dense()
        noise = torch.rand_like(adj) * 0.01  # tie breaking, as in the reference code
        top = (adj + noise).topk(self.k, dim=1).indices
        mask = torch.zeros_like(adj).scatter_(1, top, 1.0)
        return adj * mask


class DilatedInception(nn.Module):
    KERNELS = (2, 3, 6, 7)

    def __init__(self, cin: int, cout: int, dilation: int):
        super().__init__()
        c = cout // len(self.KERNELS)
        self.convs = nn.ModuleList(nn.Conv2d(cin, c, (1, k), dilation=(1, dilation)) for k in self.KERNELS)

    def forward(self, x):
        outs = [conv(x) for conv in self.convs]
        t = outs[-1].size(3)  # the largest kernel gives the shortest output
        return torch.cat([o[..., -t:] for o in outs], dim=1)


class MixProp(nn.Module):
    def __init__(self, cin: int, cout: int, depth: int, alpha: float, dropout: float):
        super().__init__()
        self.mlp = nn.Conv2d((depth + 1) * cin, cout, 1)
        self.depth, self.alpha, self.dropout = depth, alpha, dropout

    def forward(self, x, adj):
        a = adj + torch.eye(adj.size(0), device=adj.device)
        a = a / a.sum(1, keepdim=True)
        h, out = x, [x]
        for _ in range(self.depth):
            h = self.alpha * x + (1 - self.alpha) * torch.einsum("bcwl,vw->bcvl", h, a)
            out.append(h)
        return F.dropout(self.mlp(torch.cat(out, dim=1)), self.dropout, self.training)


class MTGNN(nn.Module):
    def __init__(self, n_nodes: int, in_dim: int, seq_len: int, horizon: int, graph_mode: str = "learned",
                 fixed_adj: torch.Tensor | None = None, k: int = 8, node_dim: int = 16, layers: int = 3,
                 channels: int = 16, skip_channels: int = 32, end_channels: int = 64, gcn_depth: int = 2,
                 prop_alpha: float = 0.05, dropout: float = 0.3):
        super().__init__()
        self.graph_mode, self.dropout = graph_mode, dropout
        if graph_mode == "learned":
            self.gc = GraphConstructor(n_nodes, k, node_dim)
        elif graph_mode == "fixed":
            self.register_buffer("fixed_adj", fixed_adj.float())
        kmax = max(DilatedInception.KERNELS)
        self.receptive = layers * (kmax - 1) + 1
        self.seq_len = seq_len
        t = max(seq_len, self.receptive)
        self.start = nn.Conv2d(in_dim, channels, 1)
        self.skip0 = nn.Conv2d(in_dim, skip_channels, (1, t))
        self.filt, self.gate, self.skips, self.g1, self.g2, self.norms = (nn.ModuleList() for _ in range(6))
        for i in range(layers):
            t -= kmax - 1
            self.filt.append(DilatedInception(channels, channels, 1))
            self.gate.append(DilatedInception(channels, channels, 1))
            self.skips.append(nn.Conv2d(channels, skip_channels, (1, t)))
            if graph_mode != "none":
                self.g1.append(MixProp(channels, channels, gcn_depth, prop_alpha, dropout))
                self.g2.append(MixProp(channels, channels, gcn_depth, prop_alpha, dropout))
            else:
                self.g1.append(nn.Conv2d(channels, channels, 1))
            self.norms.append(nn.LayerNorm([channels, n_nodes, t], elementwise_affine=True))
        self.skipE = nn.Conv2d(channels, skip_channels, (1, t))
        self.end1 = nn.Conv2d(skip_channels, end_channels, 1)
        self.end2 = nn.Conv2d(end_channels, horizon, 1)

    def adjacency(self) -> torch.Tensor | None:
        if self.graph_mode == "learned":
            return self.gc()
        if self.graph_mode == "fixed":
            return self.fixed_adj
        return None

    def forward(self, x):
        if x.size(3) < self.receptive:
            x = F.pad(x, (self.receptive - x.size(3), 0))
        adj = self.adjacency()
        skip = self.skip0(F.dropout(x, self.dropout, self.training))
        x = self.start(x)
        for i in range(len(self.filt)):
            res = x
            x = torch.tanh(self.filt[i](x)) * torch.sigmoid(self.gate[i](x))
            x = F.dropout(x, self.dropout, self.training)
            skip = skip + self.skips[i](x)
            if adj is not None:
                x = self.g1[i](x, adj) + self.g2[i](x, adj.T)
            else:
                x = self.g1[i](x)
            x = x + res[..., -x.size(3):]
            x = self.norms[i](x)
        skip = skip + self.skipE(x)
        out = self.end2(F.relu(self.end1(F.relu(skip))))  # [B, horizon, N, 1]
        return out.squeeze(-1)
