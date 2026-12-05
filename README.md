# Yard Outfitter (source)

Private source for Yard Outfitter by VOIDMONKX. The public site is a scrambled copy that lives in a separate public repo.

- `site/play.html` — the game, readable
- `site/index.html` + `site/assets/` — landing page, trailer, images
- `trailer/` — scripts that filmed the trailer (`render.mjs`, `trailer.html`) and made its music (`music.py`)
- `tools/minify.mjs` — makes the scrambled copy for the public site

## Publish an update

```
npm i html-minifier-terser
cp -r site/. ../public-site/
node tools/minify.mjs site/play.html ../public-site/play.html
node tools/minify.mjs site/index.html ../public-site/index.html
```
Then commit and push the public repo.
