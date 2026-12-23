export const en = {
  statusTitle: "System status, checked every 5 seconds",
  database: "Database",
  ok: "OK",
  unavailable: "Unavailable",
  checking: "Checking",
  unknown: "Unknown",
  apiHelp: "The backend is not answering. Start it, and this page will update by itself.",
  databaseHelp: "MongoDB is not answering. Start it with: docker compose up -d",
  databaseUnknown: "We can only check the database when the API is running.",
  language: "Language",
};

export type Text = typeof en;
