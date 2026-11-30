"""CLI wrapper: build the flagship guidance table."""
from .guidance import build_flagship

if __name__ == "__main__":
    g = build_flagship()
    print(g.groupby(["ticker", "metric"]).size().to_string())
