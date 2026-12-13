import setuptools

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setuptools.setup(
    name="ojtool",
    version="0.2.0",
    author="elecraft",
    author_email="elecraft@outlook.com",
    description="Online Judge test data generator with Hydro subtask support.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/ElementCraft/python-ojtool",
    project_urls={
        "Bug Tracker": "https://github.com/ElementCraft/python-ojtool/issues",
    },
    license="MIT",
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Topic :: Software Development :: Testing",
    ],
    package_dir={"": "src"},
    packages=setuptools.find_packages(where="src"),
    python_requires=">=3.8",
    install_requires=[],
)
