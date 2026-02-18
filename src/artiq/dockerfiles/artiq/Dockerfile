
ARG SUPPORT_REGISTRY
FROM ${SUPPORT_REGISTRY}/artiq-base

RUN mkdir artiq

COPY . artiq

RUN pip install -e artiq/

# Build wheel
RUN cd artiq && python setup.py bdist_wheel -d /wheels

ARG BRANCH
RUN python -c "import artiq;print(artiq.__version__.split('.')[-1])" > /wheels/.artiq_version


