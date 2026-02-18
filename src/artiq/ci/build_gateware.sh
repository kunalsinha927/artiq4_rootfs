#!/bin/bash

export VARIANT=$1

set -e

echo "Building gateware variant: $VARIANT"

pip install -e .

export ARTIQ_VERSION=`python -c "import artiq;print(artiq.__version__.split('.')[-1])"`
export BRANCH=$CI_BUILD_REF_NAME

export BUILD_NAME="${BRANCH}.${ARTIQ_VERSION}.${VARIANT}"
echo $BUILD_NAME

python3 -m artiq.gateware.targets.kasli_cq -V ${VARIANT}

BUILD_DIR="artiq_kasli/${VARIANT}"
STAGING_DIR="kasli-${VARIANT}"
mkdir $STAGING_DIR

if test -d "${BUILD_DIR}/software/satman"; then
  cp ${BUILD_DIR}/software/satman/satman.fbi ${STAGING_DIR}/runtime.fbi
  export SATELLITE=true
  echo "Satellite build detected"
else
  cp ${BUILD_DIR}/software/runtime/runtime.fbi ${STAGING_DIR}/runtime.fbi
  export SATELLITE=false
  echo "Master build detected"
fi  
cp ${BUILD_DIR}/gateware/top.bit \
  ${BUILD_DIR}/software/bootloader/bootloader.bin \
  ${STAGING_DIR}

touch ${STAGING_DIR}/${BUILD_NAME}
tar -czf $BUILD_NAME.tar.gz ${STAGING_DIR}

# - cp $BUILD_NAME.tar.gz /opt/gateware/
cp $BUILD_NAME.tar.gz gateware.tar.gz

echo "Successfully built gateware ${BUILD_NAME}.tar.gz"