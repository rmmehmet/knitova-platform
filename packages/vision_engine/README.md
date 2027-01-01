# Vision Engine

Turns photographs into estimated visual properties: regions, colours and motifs.

**Status:** in progress. Opens PNG and JPEG files safely. In a marked part of a photo it finds one beanie, its turn-up, colour, sizes and visible density (`beanie_photo.py`), or cuts out a motif (`motif_photo.py`).

All values are estimates. The real width must be given. Their accuracy is not known: the tests use drawn beanies, and the real photos have no measured values beside them. A beanie with almost the colour of its background is not found. See [the roadmap](../../docs/DEVELOPMENT_ROADMAP.md).
