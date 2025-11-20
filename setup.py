from setuptools import setup, find_packages

setup(
    name="tictactoe",
    version="1.0.0",
    description="Immutable TicTacToe game engine with 1-based indexing",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    python_requires=">=3.10",
    install_requires=[],
    extras_require={
        "dev": ["pytest>=7.0.0"],
    },
)
