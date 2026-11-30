# Reference Image Mapping

Every supplied image gets exactly one job, stated in the prompt. "Use the references" is not
an instruction.

## Contents

- [Why roles matter](#why-roles-matter)
- [The role vocabulary](#the-role-vocabulary)
- [Writing role assignments](#writing-role-assignments)
- [The exclusion clause](#the-exclusion-clause)
- [Choosing how many references to supply](#choosing-how-many-references-to-supply)
- [Role conflicts](#role-conflicts)
- [When no references exist](#when-no-references-exist)
- [Building a reference set as you go](#building-a-reference-set-as-you-go)
- [Recording references in the panel package](#recording-references-in-the-panel-package)

## Why roles matter

A reference image contains everything in it, not just the part you care about. Supply a
photograph of an actor for facial identity and the model may also take the shirt, the
background, the lighting, the head angle, and the lens. That contamination is the main cause
of "the face is right but nothing else is" and of wardrobe that changes between panels for no
reason.

Naming the role narrows what the model should extract, and — just as importantly — the
exclusion clause tells it what to ignore.

## The role vocabulary

| Role | Supplies | Must not supply |
|---|---|---|
| `IDENTITY_REFERENCE` | Facial identity, bone structure, hairstyle, skin, distinguishing marks | Wardrobe, pose, expression, background, lighting, framing |
| `WARDROBE_REFERENCE` | Exact garments, fabric, fit, colour, layering, visible accessories | Face, body, pose, background |
| `OBJECT_REFERENCE` | A specific prop's form, scale, material, markings | Environment, hands, lighting |
| `PRODUCT_REFERENCE` | Product form, finish, proportions, badging, feature details | Background, staging, lighting |
| `VEHICLE_REFERENCE` | Model, proportions, body lines, trim, wheels, paint | Location, angle, lighting, other vehicles |
| `LOCATION_REFERENCE` | Architecture, materials, spatial layout, fixed fittings | People, props, framing, time of day |
| `COMPOSITION_REFERENCE` | Camera geometry, subject placement and scale, horizon, negative space | Identity, wardrobe, colour, content |
| `LIGHTING_REFERENCE` | Direction, quality, contrast, colour temperature | Subject, composition, location |
| `STYLE_REFERENCE` | Rendering treatment — line weight, grain, palette behaviour | Content of any kind |
| `BASE_IMAGE_TO_EDIT` | Everything, as the starting point for a targeted edit | — (this is the image being changed) |
| `CONTINUITY_REFERENCE` | A previously approved panel that this one must match | Its specific pose and framing, unless also assigned as composition |

## Writing role assignments

Number the references in the order they are supplied and state each role in one sentence,
using the word **only**.

```text
Use Reference 1 only for the character's facial identity and hairstyle.
Use Reference 2 only for the exact wardrobe.
Use Reference 3 only for the vehicle model, proportions, trim, and paint.
Use Reference 4 only for the garage architecture and materials.
Use Reference 5 only for composition and camera geometry.
Do not inherit unrelated subjects, clothing, objects, lighting, or framing from references
assigned to other roles.
```

Two things make this work: the word `only` bounds each role, and the final sentence closes
the gaps between them.

Where a reference legitimately serves two roles, say both explicitly rather than leaving the
second implied: "Use Reference 3 only for the vehicle model and its paint finish; take
nothing else from it, including the background and the sun direction."

## The exclusion clause

Always present, always last in the reference block. Adapt it to what is actually at risk:

```text
Do not inherit unrelated subjects, clothing, objects, lighting, or framing from references
assigned to other roles.
```

When a reference has a strong contaminating feature, name it:

```text
Reference 2 was photographed outdoors in direct sun; take only the garment shape and colour
from it, not its lighting or background.
```

## Choosing how many references to supply

More references is not better. Each one adds contamination risk and dilutes the others'
influence.

- **One or two** for most panels: identity plus location, or vehicle plus location.
- **Three or four** when a panel carries an identity, a wardrobe, a product, and a place that
  all matter.
- **Five or more** only when a hero panel genuinely requires it, and expect to spend more
  iterations resolving conflicts.

A `CONTINUITY_REFERENCE` from an already-approved panel is usually worth more than two extra
descriptive references, because it carries identity, wardrobe, and light together in a form
the model has already produced successfully.

## Role conflicts

Conflicts are common and must be resolved in the prompt, not left to the model.

| Conflict | Resolution |
|---|---|
| Composition reference and location reference disagree on camera height | State the required camera height explicitly in prose; the reference roles are secondary to a stated fact |
| Lighting reference and location reference imply different key directions | Name the key direction in the lighting sentence and note that the location reference's own light must be ignored |
| Identity reference has a different hairstyle from the continuity reference | Decide which is canonical, state it, and update the continuity bible so it does not recur |
| Two wardrobe references from different scenes | Assign one per scene in the bible; supply only the scene's own |
| Style reference contains people | Say "take only the rendering treatment from Reference 5; ignore its subject entirely" |

Any conflict that appears twice is a continuity-bible problem, not a prompt problem. Fix it
upstream.

## When no references exist

Most projects start with none. Then the continuity bible *is* the reference: a written
identity description, written wardrobe, written location. That works, with two caveats:

- Written descriptions drift more than images. Expect the first two or three panels to
  produce the canon rather than follow it.
- So generate the identity-defining panel first, approve it, and promote it to
  `IDENTITY_REFERENCE` / `CONTINUITY_REFERENCE` for everything after.

State this plan in the panel packages: "PNL_SC01_S020_A is the identity-defining panel;
approve it before generating any other panel containing CHAR_A."

## Building a reference set as you go

A practical order for a project with no supplied images:

1. **Identity panel** — a clean, well-lit frame of each principal character, front or
   three-quarter, neutral expression. Not necessarily a panel from the film.
2. **Location plate** — a wide frame of each location with the architectural anchors visible,
   generated before any panel set in that location.
3. **Product / vehicle plate** — a clean three-quarter view establishing proportions.
4. **First hero panel** — once the above are approved, the hero panel inherits all three.
5. **Everything else** — using approved panels as continuity references and targeted edits
   where possible.

This front-loads the consistency work into three or four images instead of fighting drift
across thirty.

## Recording references in the panel package

Two fields, kept separate:

```text
Required references
  R1  IDENTITY_REFERENCE     CHAR_A — approved identity panel PNL_SC01_S020_A
  R2  WARDROBE_REFERENCE     CHAR_A scene-1 wardrobe (charcoal overcoat, grey crew-neck)
  R3  LOCATION_REFERENCE     LOC_OFFICE — approved location plate
  R4  OBJECT_REFERENCE       PROP_FOLDER — manila folder, closed

Reference-role mapping (as written into the prompt)
  Use Reference 1 only for facial identity and hairstyle.
  Use Reference 2 only for the exact wardrobe.
  Use Reference 3 only for the office architecture, wall colour, and window frame.
  Use Reference 4 only for the folder's colour, size, and edge condition.
  Do not inherit unrelated subjects, clothing, objects, lighting, or framing from references
  assigned to other roles.
```

The first field is for whoever assembles the generation job. The second is literal prompt
text. Keeping them separate stops the assembly notes leaking into the model input.
