


# How to run Docker 
NOTE - for local builds need to have docker desktop running (otherwise you get docker daemon not running error). 

## BUILDING the image:
## build for LINUX x86_64 architecture 
`docker build --platform linux/amd64 -t blakebowen/scancestry .`
## interactive terminal inside the docker container 
`docker run -it --rm blakebowen/scancestry`

## run a script from within the docker environment 
`docker run -it blakebowen/scancestry /usr/bin/bash -c "scancestry/scripts/helloworld.sh"`

# pushing image to docker hub repository:

    1. make the repository "blakebowen/scancestry" on docker hub. It can be set to private or public. 
    2. run docker push blakebowen/scancestry

# creating singularity image from the docker image (can use this to get the .sif on brenner as well)
`singularity pull --docker-login docker://blakebowen/scancestry:latest`
# running scripts from within the .sif
singularity exec scancestry_latest.sif /scancestry/scripts/helloworld.sh
* for some reason this works on brenner but not on local machine: might be only working on linux x86 and not arm laptop