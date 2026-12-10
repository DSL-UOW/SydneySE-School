PORT ?= 4000
IMAGE := jekyll/jekyll:4.2.2
# _config.yml carries the Pages baseurl, so the local targets override it back to
# the root. Use `--baseurl /`, not `--baseurl ""` or `--baseurl=`: the Jekyll CLI
# turns an empty value into the literal string "''", which breaks every asset URL.
# `build-pages` builds the deployed form.
BASEURL_PAGES := /SydneySE-School

.PHONY: build build-pages serve clean verify

build:  ## build _site for local preview, served at the root
	docker run --rm -v "$(PWD):/srv/jekyll" -w /srv/jekyll $(IMAGE) \
		jekyll build --baseurl /

build-pages:  ## build _site exactly as GitHub Pages serves it (under /SydneySE-School/)
	docker run --rm -v "$(PWD):/srv/jekyll" -w /srv/jekyll -e JEKYLL_ENV=production $(IMAGE) \
		jekyll build --baseurl "$(BASEURL_PAGES)"

serve:  ## build and serve at http://127.0.0.1:$(PORT)
	docker run --rm -it -p $(PORT):4000 -v "$(PWD):/srv/jekyll" -w /srv/jekyll $(IMAGE) \
		jekyll serve --host 0.0.0.0 --port 4000 --baseurl /

verify: build  ## check the built site over HTTP
	python3 scripts/verify.py

clean:
	docker run --rm -v "$(PWD):/srv/jekyll" -w /srv/jekyll $(IMAGE) jekyll clean
