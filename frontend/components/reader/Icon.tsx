const paths = {
  story: "M12 6C8.7 3.8 5.2 4.1 2 5v14c3.5-1.1 6.7-.9 10 1 3.3-1.9 6.5-2.1 10-1V5c-3.2-.9-6.7-1.2-10 1Zm0 0v14",
  review: "M12 2.6C8.5 5.1 6.2 5.4 3.7 6c0 8.5 1.8 12.5 8.3 15.5C18.5 18.5 20.3 14.5 20.3 6 17.8 5.4 15.5 5.1 12 2.6ZM8.7 11.6l2.2 2.3 4.5-4.8",
  compare: "M15 12a6.5 6.5 0 1 1-13 0 6.5 6.5 0 1 1 13 0Zm7 0a6.5 6.5 0 1 1-13 0 6.5 6.5 0 1 1 13 0Z",
  time: "M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0ZM12 6.7V12l3.4 2.3",
  print: "M6 8V3h12v5M6 17H3a1 1 0 0 1-1-1v-6a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v6a1 1 0 0 1-1 1h-3M6 14h12v7H6zm11-3h1",
  copy: "m10.5 13.5 3-3M12 6l1.5-1.5a4.25 4.25 0 1 1 6 6L16 14a4.25 4.25 0 0 1-6 0m4-4a4.25 4.25 0 0 0-6 0l-3.5 3.5a4.25 4.25 0 1 0 6 6L12 18",
  external: "M5 19 19 5M6 5h13v13",
  back: "M19.5 12H4m6.5-7L4 12l6.5 7",
  up: "M12 20V4m-7 7 7-7 7 7",
  check: "m4.5 12 5 5L20 6",
  close: "M5 5l14 14m0-14L5 19",
  expand: "M8.5 4H4v4.5M15.5 4H20v4.5M4 15.5V20h4.5m7 0H20v-4.5",
  context: "M4 13c0 2.1.9 4.8 2.8 6.4M20 11c0-2.1-.9-4.8-2.8-6.4M3 8a9.8 9.8 0 0 1 10-6M21 16a9.8 9.8 0 0 1-10 6M12 7l1.4 3.6L17 12l-3.6 1.4L12 17l-1.4-3.6L7 12l3.6-1.4Z",
  layers: "m2 7 10-5 10 5-10 5L2 7Zm0 5 10 5 10-5M2 17l10 5 10-5",
};

export default function Icon({ name, size = 20 }: { name: keyof typeof paths; size?: number }) {
  return (
    <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24"
      fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d={paths[name]} />
    </svg>
  );
}

export function WordmarkSymbol() {
  return (
    <svg aria-hidden="true" width="32" height="32" viewBox="0 0 32 32" className="rd-logo">
      <path fill="#123491" d="M1 12 22 4v14L1 26z" />
      <path fill="#235CFF" d="M3 5.2c0-1 .9-1.7 1.9-1.5L29 9.5v16.2c0 1-.9 1.7-1.9 1.5L3 21.5z" />
      <path stroke="white" strokeWidth="2.25" d="m8 10.1 16 3.8M8 14.5l16 3.8M8 18.9l10 2.4" />
    </svg>
  );
}
