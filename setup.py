from setuptools import setup, find_packages

with open("requirements.txt", "r") as f:
    requirements = [line.strip() for line in f if line.strip() and not line.startswith("#")]

setup(
    name="integrator-miner",
    version="1.0.0",
    description="Warehouse automation integrator opportunity miner",
    packages=find_packages(),
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "integrator-miner=integrator_miner.cli:app",
        ],
    },
    python_requires=">=3.8",
    author="Warehouse Intelligence Team",
    author_email="team@warehouse-intel.com",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
) 