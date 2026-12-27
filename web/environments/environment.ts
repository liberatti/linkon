import packageJson from '../package.json';

const host = typeof window !== 'undefined' ? window.location.hostname : 'localhost';
const appContext = "linkon";

export const environment = {
  name: "linkon",
  production: false,
  appContext,
  apiUrl: `http://${host}:5000/${appContext}`,
  apiDateFormat: "YYYY-MM-DDTHH:mm:ss.SSS[Z]",
  version: packageJson.version + "-dev"
};

