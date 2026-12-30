# SmartNews reader illustrations

For licensed photography and the public credits page, see [editorial feeds](EDITORIAL_FEEDS.md). The following notes describe the December 29 illustrations.

The [reader](../frontend/components/reader/Reader.tsx) selects illustrations by the edition ID or the canonical ID of a pair of reports. Each is an original conceptual illustration. A caption identifies SmartNews and AI generation. It should never be presented as a photograph of the event or evidence for a claim.

The built-in Imagegen tool generated the original files from the prompts below, without an API key, reference photos or an external image service in the website. Each prompt consists of the common direction followed by one subject paragraph, separated by a line break. The application serves the following WebP assets from [the local illustration directory](../frontend/public/illustrations/). Each phone file is 672 × 448 pixels and each large file is 1,152 × 768. The browser requests the larger version on demand when a reader enlarges a phone illustration. The front page uses 288 × 192 WebP thumbnails for compact mobile stories and claim links. To prepare a thumbnail from new cover art, encode a 288-pixel-wide copy with Sharp at WebP quality 79, effort 6, and the suffix `-thumb.webp`. The mobile lead prefers a 672-pixel-wide AVIF variant at quality 48 and effort 6 with the suffix `-small.avif`. The existing small WebP is the fallback.

| Subject | Large | Phone |
| --- | --- | --- |
| US House hearing | [hearing.webp](../frontend/public/illustrations/hearing.webp) | [hearing-small.webp](../frontend/public/illustrations/hearing-small.webp) |
| Claude Desktop | [desktop.webp](../frontend/public/illustrations/desktop.webp) | [desktop-small.webp](../frontend/public/illustrations/desktop-small.webp) |
| Server exports | [servers.webp](../frontend/public/illustrations/servers.webp) | [servers-small.webp](../frontend/public/illustrations/servers-small.webp) |
| University admissions | [admissions.webp](../frontend/public/illustrations/admissions.webp) | [admissions-small.webp](../frontend/public/illustrations/admissions-small.webp) |
| Caffeine study | [caffeine.webp](../frontend/public/illustrations/caffeine.webp) | [caffeine-small.webp](../frontend/public/illustrations/caffeine-small.webp) |
| SpaceX financing | [launch.webp](../frontend/public/illustrations/launch.webp) | [launch-small.webp](../frontend/public/illustrations/launch-small.webp) |
| Unavailable publisher image | [press.webp](../frontend/public/illustrations/press.webp) | [press-small.webp](../frontend/public/illustrations/press-small.webp) |

## Shared direction

Use case: illustration-story. A single full-bleed landscape 3:2 hero illustration commissioned for the news section of an award-winning independent technology and politics magazine. Art direction: a cut-paper editorial photomontage of sharply detailed photographic black-and-white cutouts with coarse vintage newsprint halftone shading, layered over a bold screenprinted color field with subtle tactile paper grain. Restrained, high contrast, sophisticated and immediately legible. Art itself from edge to edge, no page mockup. No typography, letters, digits, watermarks, logos, captions, labels or borders. Keep the primary gesture and focal subjects within the central 80% for a slight responsive crop. No glowing sci-fi, generic vector clip art or 3D render.

## Hearing

US tech executives are scheduled to testify to Congress about AI. A monumental, sharply detailed, black-and-white halftone photograph cutout of the unmistakable US Capitol dome takes up the right two thirds of the frame, seen from below, its base runs out of the frame at the bottom, small statue at top. A single dramatic large gooseneck congressional hearing microphone on a curved stem, with a thin red ring on the dark mic, rises from bottom left foreground and points towards the dome. Saturated ultramarine blue sky with a large pale icy-blue paper circle partially behind the dome, sparse fine white printed circuit-board traces and pads fanning in from the left background. The visual reads as a hearing about technology. Dramatic left-lit architecture. Do not depict people.

## Desktop

A desktop app's test of device fingerprinting. A beautifully composed close crop, slightly tilted black and white vintage photographic laptop keyboard fills the lower edge at an angle from the left. A single, large, exquisitely detailed dark ink fingerprint, with white ridges visible against the light background, lifts out of the keyboard near center-right. The upper right edge of that fingerprint subtly dissolves into a few orderly square pixels, like a device ID becoming digital. The mark is the hero. Large flat persimmon-orange paper circle behind the fingerprint, pale peach paper sky, coal-black keys without legends and small scraps of burnt orange offset print. Conceptual and simple, no hands, no human faces, no eyes, no padlock, no hoodies, no screen text.

## Servers

News on Singapore's regulated export of AI server hardware. A cinematic, close-up black and white halftone photo cutout of a real massive semiconductor chip with exposed contacts and a clean geometric bare silver die on top, being lifted as cargo by taut black cables from a container port gantry crane. Chip seen in three quarter perspective, suspended high over stacks of corrugated shipping containers at the lower edge. The chip is the clear, large hero of the image. Some containers overprinted in bright yellow gold. Strong petrol teal sky, pale mint sun and silhouettes of port cranes fading into background. Strongly graphic, clever editorial visual metaphor, broad negative space. No people, no flag.

## Admissions

Federal judge blocks a government request for US university admissions data. Balanced, compelling collage with a highly detailed ink photo of a university neoclassical colonnade receding from the right, and a single giant black graduation cap tossed into the air, a gold tassel dangling in a curve. Under the cap on the left is a sliver of torn paper with a field of halftone dots resembling a stack of records. A vivid vermilion red paper disc in the pale sky and large fields of dusty periwinkle blue. Subject is the cap and the campus. No people, no actual data, no identifiable university seal.

## Caffeine

A science story on how caffeine given to fruit flies after dark affects their behavior. A highly detailed miniature world. A black coffee surface in a halftone white ceramic espresso cup seen from above like an eclipse, a single, scientific engraving of a fruit fly in side view with translucent detailed wings and bright coral compound eyes, at large scale, floats above to the left. Dark indigo night sky with a handful of cream stars and an airy pale yellow crescent moon. A golden yellow paper disc behind the coffee cup. Old natural history engraved print meets lush modern editorial collage. Restrained and beautiful. No people.

## Launch

A news article about investment banks and a reported space company initial public offering. A white contemporary two-stage rocket in ink halftone seen in three-quarter view soaring diagonally up to the right, with a stream of large rolling clouds of halftone exhaust curving behind, rising out of the colonnaded facade of a stock exchange in the lower left. Pale mint verdigris paper backdrop, a bold orange sun, a subtle grid of light lines in back. Confident diagonal composition, crisp details. No financial charts, no implied upward arrows, no people, no launch tower.

## Press

A self-referential illustration of journalism and close reading, for articles where publisher photography is unavailable. Two crisp folded newspapers lie diagonally across a vivid blue desk, top-down. A single physical round magnifying glass in brushed metal with a black bakelite handle rests on the top paper, offset slightly right, showing very enlarged halftone dots. Handle extends beyond bottom right. Abstract columns of dark ink bars and halftone rectangles on newsprint, no legible letters or actual words. The corner of a small yellow pencil along the left edge. Royal blue cut-paper shadows and pale blue highlights. Strong confident graphic forms. No hands, no people, no real-world publications.
