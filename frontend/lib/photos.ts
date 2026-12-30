// Only photographs with a checked original and a documented right to display them belong here.
const nasa = { license: "NASA media guidelines", terms: "https://www.nasa.gov/nasa-brand-center/images-and-media/" };

interface Photo {
  file: string;
  alt: string;
  caption: string;
  credit: string;
  original: string;
  license: string;
  terms: string;
}

export const photos: Record<string, Photo> = {
  "eu-forest-checks-20261230": {
    file: "forest",
    alt: "A patchwork of fields and forest near the Tapajós and Amazon rivers in Brazil.",
    caption: "Landsat 8 view near Santarém, Pará, Brazil, September 23, 2024.",
    credit: "Lauren Dauphin, NASA Earth Observatory, using USGS Landsat data",
    original: "https://science.nasa.gov/earth/earth-observatory/from-forest-to-field-in-para-154708/",
    ...nasa,
  },
  "sudan-food-aid-20261229": {
    file: "sudan",
    alt: "The Blue and White Nile converge in Khartoum, with fields along the riverbanks.",
    caption: "Khartoum, Sudan, seen from the EO-1 satellite on April 26, 2013.",
    credit: "Jesse Allen and Robert Simmon, NASA Earth Observatory",
    original: "https://science.nasa.gov/earth/earth-observatory/two-niles-meet-81186/",
    ...nasa,
  },
  "station-cooling-restored-20261229": {
    file: "iss",
    alt: "Astronaut Anil Menon with his visor raised outside the International Space Station.",
    caption: "Anil Menon during the second repair spacewalk, December 27, 2026.",
    credit: "NASA / Anil Menon",
    original: "https://www.nasa.gov/blogs/spacestation/2026/12/29/astronauts-complete-spacewalk-restore-station-cooling-functionality/",
    ...nasa,
  },
  "us-home-prices-october-20261229": {
    file: "house",
    alt: "Rows of houses along curving streets in suburban Las Vegas.",
    caption: "Suburban homes in Las Vegas, Nevada, April 15, 2014.",
    credit: "Marek Ślusarczyk (Tupungato)",
    original: "https://commons.wikimedia.org/wiki/File:05_Suburban_homes_in_Las_Vegas_-_American_suburbia_aerial_view.jpg",
    license: "CC BY 3.0",
    terms: "https://creativecommons.org/licenses/by/3.0/",
  },
  "everton-city-draw-20261229": {
    file: "stadium",
    alt: "The pitch and blue stands at Everton’s Hill Dickinson Stadium in Liverpool.",
    caption: "Hill Dickinson Stadium in Liverpool, May 17, 2026.",
    credit: "Tomsk Toffee",
    original: "https://commons.wikimedia.org/wiki/File:Hill_Dickinson_Stadium_2026_1.jpg",
    license: "CC BY-SA 4.0",
    terms: "https://creativecommons.org/licenses/by-sa/4.0/",
  },
  "hydrogel-egg-drop-20261229": {
    file: "egg",
    alt: "Three white eggs in an open carton.",
    caption: "Archive photograph of eggs in a carton, 2008.",
    credit: "M. Chambers (Mattysc, English Wikipedia)",
    original: "https://commons.wikimedia.org/wiki/File:White_Eggs_in_Carton.jpg",
    license: "CC BY-SA 3.0",
    terms: "https://creativecommons.org/licenses/by-sa/3.0/",
  },
};
