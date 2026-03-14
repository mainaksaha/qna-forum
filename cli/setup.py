from setuptools import setup

setup(
    name="qna-cli",
    version="0.1.0",
    py_modules=["qna", "client", "cli_config"],
    install_requires=["typer[all]>=0.15.0", "rich>=13.0.0", "requests>=2.31.0"],
    entry_points={
        "console_scripts": ["qna=qna:app"],
    },
)
