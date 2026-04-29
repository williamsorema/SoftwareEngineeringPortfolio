// Support for CSS files
declare module '*.css' {
  const classes: { [key: string]: string };
  export default classes;
}

// Support for PNG files
declare module '*.png' {
  const value: string;
  export default value;
}

// Support for JPG files
declare module '*.jpg' {
  const value: string;
  export default value;
}

// Support for MP4 files
declare module '*.mp4' {
  const value: string;
  export default value;
}

// Support for SVG files
declare module '*.svg' {
  const ReactComponent: React.FunctionComponent<React.SVGProps<SVGSVGElement>>;
  const content: string;
  export { ReactComponent };
  export default content;
}