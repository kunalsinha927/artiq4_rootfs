#Creates an image from miniconda debian base, adds an artiq-user, copies in giant directory and adds it to path
FROM continuumio/miniconda3

#Create artiq user
RUN useradd -ms /bin/bash -G plugdev artiq-user

RUN apt-get update && apt-get install -y git libgl1-mesa-dev make build-essential && \
	conda update -n base -c defaults conda && \
	conda clean --yes --all

#Switch back to artiq user
USER artiq-user

RUN conda create -n artiq -c m-labs -c conda-forge llvmlite-artiq numpy \
	scipy six python-dateutil prettytable h5py quamash pyqtgraph pycparser \
	cffi pygit2 idna chardet async-timeout \
	multidict attrs yarl aiohttp regex pythonparser python-Levenshtein && \
	conda clean --yes --all

RUN . /opt/conda/etc/profile.d/conda.sh && \
	conda activate artiq




