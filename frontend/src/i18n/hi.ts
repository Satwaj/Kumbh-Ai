import type { Text } from "./en";

export const hi: Text = {
  statusTitle: "सिस्टम की स्थिति, हर 5 सेकंड में जाँची जाती है",
  database: "डेटाबेस",
  ok: "ठीक है",
  unavailable: "उपलब्ध नहीं",
  checking: "जाँच जारी",
  unknown: "पता नहीं",
  apiHelp: "बैकएंड जवाब नहीं दे रहा। उसे चालू कीजिए, यह पेज अपने आप अपडेट हो जाएगा।",
  databaseHelp: "MongoDB जवाब नहीं दे रहा। इसे चालू कीजिए: docker compose up -d",
  databaseUnknown: "डेटाबेस की जाँच तभी हो सकती है जब API चल रहा हो।",
  language: "भाषा",
};
