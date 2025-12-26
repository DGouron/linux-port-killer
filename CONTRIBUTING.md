# Contributing to Linux Port Killer

Thank you for your interest in contributing to Linux Port Killer! This document provides guidelines for contributing to the project.

## How to Contribute

### Reporting Bugs

1. Check if the bug has already been reported in [Issues](https://github.com/DGouron/linux-port-killer/issues)
2. If not, create a new issue with:
   - A clear, descriptive title
   - Steps to reproduce the bug
   - Expected vs actual behavior
   - Your Linux distribution and version
   - Python version (`python3 --version`)

### Suggesting Features

1. Check existing issues for similar suggestions
2. Create a new issue with the `enhancement` label
3. Describe the feature and why it would be useful

### Pull Requests

1. Fork the repository
2. Create a new branch from `develop`:
   ```bash
   git checkout develop
   git checkout -b feature/your-feature-name
   ```
3. Make your changes
4. Test your changes locally
5. Commit with a clear message:
   ```bash
   git commit -m "Add: description of your change"
   ```
6. Push to your fork and create a Pull Request to `develop`

## Code Style

- Follow PEP 8 for Python code
- Use type hints where possible
- Keep functions small and focused
- Add docstrings to functions and classes

## Commit Messages

Use clear, descriptive commit messages:
- `Add: new feature description`
- `Fix: bug description`
- `Update: what was updated`
- `Remove: what was removed`
- `Refactor: what was refactored`

## Development Setup

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/linux-port-killer.git
cd linux-port-killer

# Install dependencies
sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-appindicator3-0.1

# Run locally
./run.sh
```

## Questions?

Feel free to open an issue if you have any questions!
