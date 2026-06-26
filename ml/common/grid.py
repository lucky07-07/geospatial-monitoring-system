"""Spatial grid for spatio-temporal density aggregation.

A regular lat/lon grid that bins point entities into cells. Cells double as
graph nodes for the STGCN models — `adjacency()` exposes the 4-neighbour
spatial graph used to model spatial relationships between regions.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SpatialGrid:
    resolution_deg: float = 15.0

    @property
    def n_cols(self) -> int:
        return int(round(360.0 / self.resolution_deg))

    @property
    def n_rows(self) -> int:
        return int(round(180.0 / self.resolution_deg))

    @property
    def n_cells(self) -> int:
        return self.n_cols * self.n_rows

    def cell_of(self, lon: float, lat: float) -> tuple[int, int]:
        """(row, col) cell index for a coordinate."""
        lon = ((lon + 180.0) % 360.0)
        lat = max(-89.999, min(89.999, lat)) + 90.0
        col = min(self.n_cols - 1, int(lon / self.resolution_deg))
        row = min(self.n_rows - 1, int(lat / self.resolution_deg))
        return row, col

    def cell_index(self, row: int, col: int) -> int:
        return row * self.n_cols + col

    def cell_center(self, row: int, col: int) -> tuple[float, float]:
        lon = -180.0 + (col + 0.5) * self.resolution_deg
        lat = -90.0 + (row + 0.5) * self.resolution_deg
        return lon, lat

    def cell_bounds(self, row: int, col: int) -> tuple[float, float, float, float]:
        """(west, south, east, north) for a cell."""
        west = -180.0 + col * self.resolution_deg
        south = -90.0 + row * self.resolution_deg
        return west, south, west + self.resolution_deg, south + self.resolution_deg

    def density(self, points: list[tuple[float, float]]) -> list[list[int]]:
        """Count points per cell -> 2D grid [n_rows][n_cols]."""
        grid = [[0] * self.n_cols for _ in range(self.n_rows)]
        for lon, lat in points:
            if lon is None or lat is None:
                continue
            row, col = self.cell_of(lon, lat)
            grid[row][col] += 1
        return grid

    def to_cell_list(self, grid: list[list[int]], predicted_grid=None) -> list[dict]:
        """Flatten a density grid to a render-friendly cell list (non-empty cells)."""
        cells = []
        for r in range(self.n_rows):
            for c in range(self.n_cols):
                count = grid[r][c]
                pred = predicted_grid[r][c] if predicted_grid is not None else None
                if count == 0 and (pred is None or pred == 0):
                    continue
                lon, lat = self.cell_center(r, c)
                west, south, east, north = self.cell_bounds(r, c)
                cells.append(
                    {
                        "row": r,
                        "col": c,
                        "lon": round(lon, 4),
                        "lat": round(lat, 4),
                        "bounds": [round(west, 4), round(south, 4),
                                   round(east, 4), round(north, 4)],
                        "count": count,
                        "predicted": pred,
                    }
                )
        return cells

    def adjacency(self) -> list[tuple[int, int]]:
        """4-neighbour edges between cells (the STGCN spatial graph).

        Longitude wraps; latitude does not.
        """
        edges: list[tuple[int, int]] = []
        for r in range(self.n_rows):
            for c in range(self.n_cols):
                idx = self.cell_index(r, c)
                # east neighbour (wraps)
                edges.append((idx, self.cell_index(r, (c + 1) % self.n_cols)))
                # north neighbour (no wrap)
                if r + 1 < self.n_rows:
                    edges.append((idx, self.cell_index(r + 1, c)))
        return edges
