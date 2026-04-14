from setuptools import setup, find_packages

setup(
    name="zettel-fetch",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "duckduckgo_search",
        "requests",
        "Pillow",
        "PyYAML",
    ],
    entry_points={
        "console_scripts": [
            "zettel-fetch=zettel_fetch.__main__:main",
        ],
    },
)
