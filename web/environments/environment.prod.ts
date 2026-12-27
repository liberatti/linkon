import packageJson from '../package.json';

const appContext = "linkon";

export const environment = {
  name: "Linkon",
  production: true,
  appContext,
  apiUrl: `${window.location.protocol}//${window.location.hostname}${window.location.port ? `:${window.location.port}` : ''}/${appContext}`,
  apiDateFormat: "YYYY-MM-DDTHH:mm:ss.SSS[Z]",
  version: packageJson.version
};