export const siteConfig={
  baseUrl:import.meta.env.VITE_SITE_BASE_URL||'http://localhost:5173',
  controllerName:import.meta.env.VITE_CONTROLLER_NAME||'Trace Notes local operator',
  controllerEmail:import.meta.env.VITE_CONTROLLER_EMAIL||'privacy@localhost.invalid',
  dpcRegistration:import.meta.env.VITE_DPC_REGISTRATION||'Pending before launch',
  processors:(import.meta.env.VITE_PROCESSORS||'No external providers configured').split('|')
}
