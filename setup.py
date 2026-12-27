from setuptools import setup, find_packages

# Changing the version on the main branch releases it.
version = open("VERSION").read().strip()

# Setup the package.
setup(
    name="pyeldom",
    version=version,
    description="A Python client for the Eldom API",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="Daniel Gospodinow",
    author_email="danielgospodinow@gmail.com",
    url="https://github.com/qbaware/pyeldom",
    packages=find_packages(),
    install_requires=[
        # Home Assistant pins some of these, so don't require exact versions.
        "aiohttp>=3",
        "pycryptodome>=3.6.6",
        "PyJWT>=2",
    ],
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.6",
)
