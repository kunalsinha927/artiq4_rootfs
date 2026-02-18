#!/bin/bash

set -e 

docker login -u $CI_REGISTRY_USER -p $CI_REGISTRY_PASSWORD $CI_REGISTRY

docker build -f dockerfiles/artiq/Dockerfile . \
    --build-arg BRANCH=${CI_BUILD_REF_NAME} \
    --build-arg SUPPORT_REGISTRY=${SUPPORT_REGISTRY} \
    --tag $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA  
    # --tag $CI_REGISTRY_IMAGE:latest 

docker push $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA
# docker push $CI_REGISTRY_IMAGE:latest

# Temporarily create container and copy out wheels
mkdir wheels
export CID=$(docker create $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA) 
docker cp $CID:wheels .
docker rm $CID

export BUILD_NAME=$(cat wheels/.artiq_version)
echo $BUILD_NAME 

docker build -t wheels:$BUILD_NAME \
  -f dockerfiles/gateware/Dockerfile \
  --tag $CI_REGISTRY_IMAGE/wheels:$BUILD_NAME \
  wheels/

docker push $CI_REGISTRY_IMAGE/wheels:$BUILD_NAME
