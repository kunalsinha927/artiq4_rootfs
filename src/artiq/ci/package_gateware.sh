#!/bin/bash

set -e 

docker login -u $CI_REGISTRY_USER -p $CI_REGISTRY_PASSWORD $CI_REGISTRY


export BRANCH=$CI_BUILD_REF_NAME
mkdir context
tar -C context -xzf gateware.tar.gz 
find -name $BRANCH*
export BUILD_NAME=`cd context/*; find -name $BRANCH* | sed "s|^\\./||"`
echo $BUILD_NAME 

docker build -t gateware:$BUILD_NAME \
  -f dockerfiles/gateware/Dockerfile \
  --tag $CI_REGISTRY_IMAGE/gateware:$BUILD_NAME \
  context/

docker push $CI_REGISTRY_IMAGE/gateware:$BUILD_NAME
