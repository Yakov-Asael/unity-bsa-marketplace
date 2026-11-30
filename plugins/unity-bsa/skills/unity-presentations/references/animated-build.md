# Animated Build (the "present well" layer)

An add-on to the normal pipeline in `build-and-deliver.md`. It does not change the template, palette, density or delivery rules. It only makes the finished deck build itself on screen. Idea over exact effects.

**Principle:** every content slide builds itself in reading order, so the presenter never reveals a wall of content. Nothing moves for its own sake.

**On by default** for decks that will be presented. Skip it (static deck) when the user says so, or when the deck is a read-only document to be sent around.

## Animation rules

- **Transition:** soft fade between all slides, medium speed.
- **Entrance:** fade-in, starts automatically when the slide appears (no clicks), staggered ~0.25 s per unit, 0.45 s fade. Use ~0.23 s when a slide has more than 12 units.
- **Never animate chrome:** section tracker, title, subtitle, slide number.
- **Animate by unit, not by shape.** A unit is one card, step box, table, callout strip or flowchart node. Everything inside it (background, icon, text, outgoing arrow) fades together.
- **Reading order.** Flowcharts and step flows reveal in process order, arrows included, so the animation tells the story. Two columns: left, then right.
- **Special slides:** dividers reveal ghost number, number, title, subtitle. Cover reveals rings, title, subtitle, date. Agenda reveals one row at a time.

## Polish (style, on top of the template)

Section tracker top right with the current section highlighted. Soft card shadows. Icons in light-blue circles. Ghost numerals on dividers. Thin rings on dark slides. Keep the deck's palette and fonts from `deck-templates.md` (brand blue, `#141514`, Inter), one idea per slide, detail in notes.

## Build

1. **Generate the .pptx with pptxgenjs.** Give every shape of a unit the same `objectName` (`U001`, `U002`, ...) in reading order. Chrome shapes get no name. Restart numbering on every slide.
2. **Post-process the saved file** with the bundled script:

```bash
python3 <skill>/scripts/animate.py deck.pptx deck-animated.pptx
```

It adds `<p:transition spd="med"><p:fade/></p:transition>` and a `<p:timing>` tree before `</p:sld>`: one fade entrance (presetID 10) per shape, `withEffect`, delay = unit index x stagger. Options: `--stagger 250`, `--fast-stagger 230`, `--fade 450` (milliseconds). It validates each slide's XML, leaves shapes without a `U###` name alone, and skips slides that already have a timing tree or transition, so it is safe to re-run.

3. **Validate, render, check every slide.** Open the result, confirm each slide has the expected unit count (the script prints it), and render to images to check the final state of every slide.

### Helper pattern for step 1

Wrap `addShape`, `addText`, `addImage`, `addTable` on the slide so body shapes pick up the current unit name automatically. Start a new unit (`nu()`) at the top of each card, step box, table, strip or flowchart node, and for each arrow after its source node's unit has been used up (an arrow belongs to the node it leaves).

```js
let cur = null, uc = 0;
const nu = () => (cur = 'U' + String(++uc).padStart(3, '0'));

function mk(bg) {
  const s = pres.addSlide(); s.background = { color: bg }; uc = 0; cur = null; s._body = false;
  const named = (o) => (!s._body ? o : { ...o, objectName: cur || nu() });
  for (const m of ['addShape', 'addText']) { const f = s[m].bind(s); s[m] = (k, o) => f(k, named(o)); }
  const img = s.addImage.bind(s); s.addImage = (o) => img(named(o));
  const tbl = s.addTable.bind(s); s.addTable = (k, o) => tbl(k, named(o));
  return s;
}
// Build chrome first (s._body is false), then set s._body = true and call nu() per unit.
```

## Tell the user (every time this layer is used)

- The Google Slides API cannot create animations. They survive only through the `.pptx` import, so check **Present mode once** after importing.
- Later edits that move or resize existing shapes keep their animations. New shapes will not animate.
