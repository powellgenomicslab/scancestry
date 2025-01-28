


# How to run Docker 
NOTE - for local builds need to have docker desktop running (otherwise you get docker daemon not running error). 

## BUILDING the image:
## build for LINUX x86_64 architecture 
`docker buildx build --platform linux/amd64 -t blakebowen/scancestry:0.0 .`
build and push to dockerhub 
`docker buildx build --platform linux/amd64 --push -t blakebowen/scancestry:0.0 .`

build and disable cache (sometimes required for image to be updated with new changes)
`docker buildx build --platform linux/amd64 --no-cache -t blakebowen/scancestry:0.0 .`

## interactive terminal inside the docker container 
`docker run -it --rm blakebowen/scancestry:0.0`

## run a script from within the docker environment 
`docker run -it blakebowen/scancestry /usr/bin/bash -c "scancestry/scripts/helloworld.sh"`

# pushing image to docker hub repository:

    1. make the repository "blakebowen/scancestry" on docker hub. It can be set to private or public. 
    2. login to docker locally 
    `docker login`
    3. run 
    `docker push blakebowen/scancestry:0.0`


# creating singularity image from the docker image (can use this to get the .sif on brenner as well)
`singularity pull --docker-login docker://blakebowen/scancestry:0.0`
# pull, overwrite existing and don't use cached image with same tag
`singularity pull scancestry_0.0.sif --force --disable-cache --docker-login docker://blakebowen/scancestry:0.0`

# running scripts from within the .sif
singularity exec scancestry_latest.sif /scancestry/scripts/helloworld.sh
* for some reason this works on brenner but not on local machine: might be only working on linux x86 and not arm laptop