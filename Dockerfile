#
# This file is used by the .github/workflows/solr.yml action to verify
# that the solr config can be used to create a SolrCloud collection
#
ARG SOLR_VERSION=10
FROM docker.io/library/solr:${SOLR_VERSION}
WORKDIR /var/solr

#Set solr specific environment variables
ENV SOLR_HEAP=8192m
ENV SOLR_MODULES=ltr,clustering,analysis-extras,scripting,langid

# Copy the configset to the image for local use.
RUN mkdir -p /var/solr/data/configsets/adc
COPY conf/ /var/solr/data/configsets/adc/

# Copy the models directory into the Docker image
RUN mkdir -p /var/solr/models
COPY models/ /var/solr/models/
