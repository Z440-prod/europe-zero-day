#!/usr/bin/env python3
"""Build the sheets and cameos of every additional unit, building and power. Usage: production.py [NAME...]"""
from build import BASE, LABELS, main

if __name__ == "__main__":
    main([name for name in LABELS if name not in BASE])
