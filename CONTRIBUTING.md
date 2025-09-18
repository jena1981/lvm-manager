# Contributing to LVM Manager Tool

We love your input! We want to make contributing to LVM Manager Tool as easy and transparent as possible, whether it's:

- Reporting a bug
- Discussing the current state of the code
- Submitting a fix
- Proposing new features
- Becoming a maintainer

## 🚀 Development Process

We use GitHub to host code, to track issues and feature requests, as well as accept pull requests.

### Pull Request Process

1. Fork the repo and create your branch from `main`
2. If you've added code that should be tested, add tests
3. If you've changed APIs, update the documentation
4. Ensure the test suite passes
5. Make sure your code lints
6. Issue that pull request!

## 🐛 Report bugs using GitHub Issues

We use GitHub issues to track public bugs. Report a bug by [opening a new issue](https://github.com/jena1981/lvm-manager/issues).

**Great Bug Reports** tend to have:

- A quick summary and/or background
- Steps to reproduce
  - Be specific!
  - Give sample code if you can
- What you expected would happen
- What actually happens
- Notes (possibly including why you think this might be happening, or stuff you tried that didn't work)

## 🛠️ Development Setup

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/lvm-manager.git
cd lvm-manager

# Create a virtual environment
python3 -m venv venv
source venv/bin/activate

# Install development dependencies
pip install -r requirements-dev.txt

# Install pre-commit hooks
pre-commit install
```

## 📝 Coding Standards

### Python Code Style

- Follow [PEP 8](https://www.python.org/dev/peps/pep-0008/)
- Use [Black](https://github.com/psf/black) for code formatting
- Use [flake8](https://flake8.pycqa.org/) for linting
- Maximum line length: 88 characters

### Documentation

- All public functions must have docstrings
- Use Google-style docstrings
- Update README.md for significant changes
- Keep documentation in both English and Italian

### Safety First

- All new features must maintain safety-first design
- Add appropriate validation and error handling
- Include dry-run support for destructive operations
- Add comprehensive logging

## 🧪 Testing

### Running Tests

```bash
# Run all tests
python -m pytest

# Run with coverage
python -m pytest --cov=lvm_manager

# Run specific test file
python -m pytest tests/test_lvm_manager.py

# Run in verbose mode
python -m pytest -v
```

### Test Requirements

- All new functionality must have tests
- Maintain minimum 90% code coverage
- Tests should be isolated and not require root privileges
- Use mocking for LVM commands in tests

### Test Structure

```python
def test_function_name():
    """Test description following Google style."""
    # Arrange
    # Act
    # Assert
```

## 📋 Commit Guidelines

### Commit Message Format

```
type(scope): subject

body

footer
```

### Types

- **feat**: New feature
- **fix**: Bug fix
- **docs**: Documentation only changes
- **style**: Changes that don't affect code meaning
- **refactor**: Code change that neither fixes a bug nor adds a feature
- **test**: Adding missing tests
- **chore**: Changes to build process or auxiliary tools

### Examples

```
feat(cli): add volume group extension wizard

Add interactive wizard for extending volume groups with
step-by-step guidance and safety checks.

Closes #123
```

```
fix(manager): handle missing device validation

Fix issue where device validation could fail silently
when device path contains special characters.

Fixes #456
```

## 🌍 Internationalization

### Adding New Languages

1. Create new files with appropriate suffix (e.g., `_es.py` for Spanish)
2. Translate all user-facing strings
3. Update installation scripts
4. Add language selection to CLI
5. Update documentation

### Translation Guidelines

- Maintain technical accuracy
- Keep error messages clear and actionable
- Preserve formatting for CLI output
- Test thoroughly in target language environment

## 🔒 Security Guidelines

### Security-First Development

- Never bypass safety checks
- Validate all user inputs
- Log security-relevant operations
- Handle errors gracefully without exposing system information

### Reporting Security Issues

Please **DO NOT** report security vulnerabilities through public GitHub issues.

Instead, email us directly at [security contact]. We'll work with you to resolve the issue promptly.

## 📚 Documentation Guidelines

### Code Documentation

```python
def create_logical_volume(self, vg_name: str, lv_name: str, size: str, filesystem: str = "ext4") -> bool:
    """Create a Logical Volume with filesystem.

    Args:
        vg_name: Name of the Volume Group
        lv_name: Name for the new Logical Volume
        size: Size specification (e.g., "10G", "500M")
        filesystem: Filesystem type to create (default: ext4)

    Returns:
        True if successful, False otherwise

    Raises:
        LVMSafetyError: If safety checks fail
        LVMError: If LVM operation fails

    Example:
        >>> lvm = LVMManager()
        >>> lvm.create_logical_volume("vg_data", "lv_home", "50G")
        True
    """
```

### README Updates

- Keep both language versions synchronized
- Update version numbers
- Add new features to feature list
- Update installation instructions if needed

## 🏷️ Release Process

### Version Numbers

We follow [Semantic Versioning](https://semver.org/):

- **MAJOR**: Incompatible API changes
- **MINOR**: Add functionality (backwards compatible)
- **PATCH**: Bug fixes (backwards compatible)

### Release Checklist

- [ ] All tests pass
- [ ] Documentation is updated
- [ ] CHANGELOG.md is updated
- [ ] Version numbers are bumped
- [ ] Both language versions are synchronized
- [ ] Security review completed

## 💼 Code of Conduct

### Our Pledge

We pledge to make participation in our project a harassment-free experience for everyone, regardless of age, body size, disability, ethnicity, gender identity and expression, level of experience, nationality, personal appearance, race, religion, or sexual identity and orientation.

### Our Standards

**Positive behavior includes:**

- Using welcoming and inclusive language
- Being respectful of differing viewpoints and experiences
- Gracefully accepting constructive criticism
- Focusing on what is best for the community
- Showing empathy towards other community members

**Unacceptable behavior includes:**

- The use of sexualized language or imagery
- Trolling, insulting/derogatory comments, and personal or political attacks
- Public or private harassment
- Publishing others' private information without explicit permission
- Other conduct which could reasonably be considered inappropriate in a professional setting

## 📞 Getting Help

### Community Support

- **GitHub Discussions**: For general questions and discussions
- **GitHub Issues**: For bug reports and feature requests
- **Documentation**: Check README and code comments first

### Direct Contact

For urgent issues or security concerns, contact the maintainers directly through GitHub.

---

## 🙏 Recognition

Contributors will be recognized in:

- **CONTRIBUTORS.md** file
- **GitHub Contributors** section
- **Release notes** for significant contributions
- **Documentation credits**

Thank you for contributing to LVM Manager Tool! 🎉