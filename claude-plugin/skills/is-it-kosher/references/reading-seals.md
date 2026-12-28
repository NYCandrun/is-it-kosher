# Reading a seal

Copy what is printed. Do not name an agency, complete a word from memory or guess a letter. What you cannot read stays empty.

## The form

```json
{
  "photo": {"width": 3024, "height": 4032, "quality": "good"},
  "view": "package",
  "product": "Honey wheat pretzels",
  "product_type": "snack",
  "needs_symbol": "yes",
  "label": "Contains wheat. Made in USA",
  "passover": false,
  "searched": true,
  "seals": [
    {
      "box": [61.5, 12.0, 66.0, 15.4],
      "first":  {"letters": "U", "shape": "circle", "star_points": 0, "marks": [], "name": "", "hebrew": "", "beside": "D", "status_words": "", "registered": false},
      "second": {"letters": "U", "shape": "circle", "star_points": 0, "marks": [], "name": "", "hebrew": "", "beside": "D", "status_words": "", "registered": false}
    }
  ]
}
```

**About the photo**

- `width`, `height`: the whole photo in pixels. `crop` prints them.
- `quality`: `good`, `fair` or `poor` (blurred, dark, glare over the seal).
- `view`: `package`, or `close-up` when the photo shows little more than one symbol.
- `searched`: `true` once you have looked at every enlarged piece.
- `label`: other wording that matters, as printed, in English and Hebrew: supervision lines, dairy, meat, pareve, Passover, mevushal, cholov Yisroel, pas Yisroel, where it was made. Leave out the marketing.
- `needs_symbol`: `not-food` for things nobody eats. `usually-not` only for a plain, unflavored food of one ingredient, or raw pasta of flour and water. Otherwise `yes`; `unknown` when unsure. Wine and grape products are always `yes`.
- `passover`: `true` when the person asks about Passover.

**About each seal**

- `box`: left, top, right, bottom in percent of the photo, tight around the emblem.
- `letters`: every letter of the emblem, left to right, in capitals: `U`, `K`, `MK`, `CRC`. Not the `D` or `P` beside it. A whole name is not letters.
- `shape`: the outline around the letters. One of `none`, `circle`, `double-circle`, `square`, `box`, `oval`, `triangle`, `star`, `diamond`, `hexagon`, `shield`, `heart`, `scroll`, `tablet`, `rosette`, `globe`, `map`, `other`.
- `star_points`: count them: `5` or `6`. `-1` if you cannot. `0` for other shapes.
- `marks`: extra parts of the emblem. From: `hebrew-ring`, `flag-blocks`, `hebrew-letter-shape`, `dots`, `gallows-stroke`, `crown`, `heart`, `scroll`, `ribbon`, `globe`, `usa-map`, `peru-map`, `map`, `leaf`, `wheat`, `grapes`, `stem`, `stripes`, `wax-edge`, `menorah`, `building`, `palm`, `star`, `other`. Put `other` for anything that is not on this list.
- `name`: English or other Latin-letter words in the emblem. `hebrew`: Hebrew words in the emblem.
- `beside`: a `D`, `P`, `DE` or `M`, or a word such as `Pareve`, right next to the emblem.
- `status_words`: product wording around it, such as `Kosher for Passover` or `חלבי`. It is not part of the seal.
- `registered`: `true` if it is only ® or ©, not a seal.

## What decides between look-alikes

- **Circle or oval?** A plain round ring is `circle`. A ring that is wider or taller than it is round is `oval`.
- **Is there a ring at all?** A letter alone is `none`. Hebrew letters running around a mark are `hebrew-ring` in `marks`, not a circle.
- **Star:** count the points. Five and six are different seals.
- **K with a block on each side** like small flags: `flag-blocks`.
- **Dots** at the sides of a letter, or a **stroke hanging over it**: put them in `marks`; never leave them out.
- **Two letters in one ring** are two letters. A stylized shape beside the middle letter is usually a letter too.
- **A heart** around a letter is `heart`, not a circle.
- **A triangle:** read every letter in it.
- A letter beside a circled letter (`Ⓤ P`) belongs in `beside`. It is one seal, not two.

## Which marks to report

Report every kosher seal, each as its own entry, even one you cannot read (leave its letters empty). Leave out brand and importer logos, and organic, halal, vegan, gluten-free and recycling marks. If a line on the label says the product is supervised but you see no emblem, put that line in `label`.
