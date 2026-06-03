from setuptools import setup, find_packages

setup(
    name="zettel-fetch",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "ddgs",  # successor to duckduckgo_search (dead); web image search for fetch_web_artists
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
