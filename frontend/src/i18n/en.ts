import type { FacilityType, Kind, Level, Urgency } from "../api/types";

type Named<K extends string> = Record<K, string>;

const levels: Record<Level, { name: string; advice: string }> = {
  low: { name: "Low", advice: "Plenty of room. A good time to go." },
  moderate: { name: "Moderate", advice: "Busy, but people are moving. Keep children close." },
  high: { name: "High", advice: "Very full. Wait, or visit another place first." },
  critical: { name: "Critical", advice: "Do not go there now. Follow the police." },
  no_data: { name: "No data", advice: "We cannot say how full this place is." },
};
const facilities: Named<FacilityType> = {
  hospital: "Hospital", pharmacy: "Medical store", toilet: "Toilet", water: "Drinking water",
  food: "Food", police: "Police", parking: "Parking",
};
const kinds: Named<Kind> = {
  crowd: "Crowd", traffic: "Traffic", medical: "Medical", security: "Security", sanitation: "Cleaning",
  water: "Water", electricity: "Electricity", infrastructure: "Road or structure", other: "Other", sos: "SOS",
};
const urgencies: Named<Urgency> = { low: "Low", medium: "Medium", high: "High", critical: "Critical" };

/** All public texts. The Hindi and Marathi files must have exactly these keys. */
export const en = {
  name: "Kumbh Suraksha",
  language: "Language",
  zones: {
    demo: "Demo Zone", ramkund: "Ramkund", panchavati: "Panchavati", kalaram: "Kalaram Temple", tapovan: "Tapovan", nashik_road: "Nashik Road Station", cbs: "CBS", trimbakeshwar: "Trimbakeshwar Temple", kushavarta: "Kushavarta Kund",
  } as Record<string, string>,
  levels,
  facilities,
  kinds,
  urgencies,
  nav: {
    label: "Main", crowd: "Crowd now", nearby: "Nearby", dates: "Snan dates", route: "Safer route",
    report: "Report a problem", lost: "Lost and found", family: "Family Guard", band: "QR safety band",
  },
  common: {
    loading: "Loading", retry: "Try again", close: "Close", send: "Send", sending: "Sending",
    choose: "Choose a place", here: "Where I am now", locating: "Finding your location",
    noPlace: "We could not read your location. Choose a place from the list.",
    simulated: "Simulated", code: "Your code", keepCode: "Write this code down. You need it to check the status.",
    status: "Status", check: "Check status", codeLabel: "Code",
  },
  errors: {
    title: "That did not work", offline: "No connection. Check your internet and try again.",
    server: "The service is not answering. Please try again.", busy: "Too many tries. Please wait a minute.",
    // The server already writes English. The other languages translate its messages here.
    known: {} as Record<string, string>,
  },
  progress: {
    new: "Received", assigned: "A team is assigned", accepted: "The team is on its way", reached: "The team has arrived",
    resolved: "Done", open: "We are looking", matched: "Good news: contact the help desk now", closed: "Closed",
  } as Record<string, string>,
  sos: {
    button: "SOS", call: "Call for help", title: "Call for help?",
    explain: "We will send your location to the control room. You do not need an account.",
    warning: "This is a student project. In a real emergency, call 112.",
    confirm: "Yes, send help", cancel: "Cancel", sending: "Sending your call", sent: "The control room has your call",
    sentWithPlace: "Your location was sent. Stay where you are if it is safe.",
    sentWithoutPlace: "We could not read your location. Tell someone near you where you are.",
    failed: "Your call was not sent",
  },
  hero: {
    first: "Your way", second: "to Ramkund",
    lead: "See how full each ghat is, find a hospital or water close by, and call for help in one tap. For everyone walking to the Nashik Kumbh.",
    action: "See the crowd now",
  },
  crowd: {
    title: "How full is it right now?",
    simulatedHelp: "The Kumbh crowd here is simulated for this project. It is not a real count.",
    full: "of the safe limit", people: "people", failed: "Crowd numbers are not available",
  },
  nearby: {
    title: "What do you need?", from: "Nearest to", none: "OpenStreetMap has none marked within 5 km.",
    unnamed: "No name on the map", failed: "Places are not available", map: "Open in Maps",
  },
  dates: {
    title: "Three mornings when the whole city walks",
    lead: "Amrit Snan days are the busiest of the Kumbh. Reach early, travel light, and agree on a meeting point before you enter the crowd.",
    days: [
      { day: "2", month: "August 2027", name: "First Amrit Snan" },
      { day: "31", month: "August 2027", name: "Second Amrit Snan" },
      { day: "11", month: "September 2027", name: "Third Amrit Snan" },
    ],
    note: "As announced by the Maharashtra government. Some reports give 12 September for Trimbakeshwar, so check the official notice before you travel.",
  },
  together: {
    title: "Going together, coming home together",
    lead: "Four things to set up before you step into the crowd.",
    route: "Two routes side by side: the shortest, and the one that keeps away from the crush.",
    lost: "Send a photo of someone missing. An officer checks every possible match.",
    family: "Get a warning when someone in your group has walked too far away.",
    band: "For children and elders. Whoever finds them can reach the help desk, without seeing your number.",
  },
  route: {
    title: "Walk the calmer way", lead: "We compare the shortest walk with one that avoids the most crowded places.",
    from: "From", to: "To", find: "Find my route", recommended: "Our route", shortest: "Shortest route",
    minutes: "min", risk: "Most crowded place on the way", noRisk: "No crowd data on this way",
    known: "We have crowd data for {share}% of this way.",
    warning: "Every way there passes a place with critical crowding. Wait if you can.",
    spread: "We are sending some people this way, so that no single road fills up.",
    same: "The shortest route is also the calmest right now.", samePlace: "Choose two different places.",
    map: "Map with both routes", empty: "Choose where you are and where you want to go.",
  },
  report: {
    title: "Tell us what is wrong", lead: "Write it the way you would say it, in English, Hindi, Marathi or Hinglish. We work out who should come.",
    text: "What has happened?", example: "Ramkund ke paas toilet bahut ganda hai", where: "Where is it?",
    done: "Your report has reached the control room", understood: "We understood it as", review: "A person will read it and decide.",
    another: "Report something else", trackTitle: "Already reported?",
    speak: "Speak instead", stopSpeaking: "I have finished", listening: "Listening. Say what is wrong and where.",
    speakHelp: "Speak in English. For Hindi or Marathi, change the language at the top. Your browser may use an online service to turn your voice into text. We receive only the text.",
    speakProblems: { blocked: "The browser may not use the microphone. Allow it, or write instead.", nothing: "We heard nothing. Try again, or write instead.", failed: "Speaking does not work right now. Please write instead." },
  },
  lost: {
    title: "Bring them home", lead: "Family and finders both send a photo. The computer suggests who it may be, and an officer always decides.",
    missing: "I am looking for someone", found: "I found someone", photo: "Photo of their face", photoHelp: "One person, face clearly visible, up to 5 MB.",
    change: "Choose another photo", personName: "Their name", age: "Age", clothes: "What they are wearing", lastSeen: "Where they were last seen",
    foundAt: "Where they are now", contact: "Your phone number", contactOptional: "Your phone number (optional)", email: "Your email (optional)",
    consent: "I agree that this photo may be used to find this person. It is deleted when the case closes, or after 7 days.",
    done: "The help desk has your photo", checkTitle: "Have a code?",
    private: "Only the help desk can see the photo and your number.",
  },
  family: {
    title: "Stay within reach", lead: "Make a group, share the code, and get a warning when someone is more than 100 metres from the leader.",
    create: "Make a group", join: "Join a group", yourName: "Your first name", groupCode: "Group code", share: "Share this code with your family",
    members: "In this group", me: "You", leader: "Leader", start: "Share my location", sharing: "Your location is being shared. Keep this page open.",
    stop: "Stop sharing", leave: "Leave the group", ends: "The group is deleted at", seen: "Seen", never: "Has not shared a place yet",
    alerts: { too_far: "Too far away", different_zone: "In a different place" } as Record<string, string>, fine: "Together",
    onlyMembers: "Only people in this group can see each other.",
  },
  band: {
    title: "A band that speaks for them", lead: "Print the QR and tie it on a child's or elder's wrist. It holds no name and no number.",
    firstName: "Their first name", contact: "Number the help desk should call", create: "Make a band", ready: "Print this now. It is shown only once.",
    print: "Print", yours: "Your bands", off: "Switch off", none: "You have no bands yet.", scanned: "Last scanned",
    signIn: "Sign in to make a band, so that only you can switch it off.",
    foundTitle: "You found {name}", foundLead: "Please stay with this person and contact the help desk.", share: "Send this place to the help desk",
    shared: "The help desk knows where you are. Thank you for staying.", inactive: "This band is not active",
  },
  account: {
    signIn: "Sign in", signUp: "Create an account", signOut: "Sign out", name: "Your name", email: "Email", password: "Password",
    passwordHelp: "At least 8 characters.", toSignUp: "I am new here", toSignIn: "I have an account",
  },
  join: {
    title: "Be counted, stay unknown", lead: "Your phone counts as one person in this zone. We store no name and no number.",
    byCode: "Join {zone}", byPlace: "Join with my location", noCode: "Scan the QR code of the zone, or join with your location.",
    joined: "You are counted in {zone}", keepOpen: "Keep this page open. We forget your phone 15 seconds after you close it.",
    leave: "Leave", inZone: "phones and people here now", notCounted: "{zone} shows simulated data, so phones are not counted there.",
    family: "Tell my family group I am here", familyDone: "Your family group knows you are at {zone}.",
  },
  footer: {
    about: "A final-year student project from Nashik. It is not an official Kumbh service.",
    emergency: "Real emergency? Call 112.", map: "Places and roads: © OpenStreetMap contributors",
    photos: "Photo credits", changed: "Photos were cropped. The evening photo of Ramkund was made warmer.",
  },
  notFound: { title: "This page is not here", home: "Go to the home page" },
};

export type Text = typeof en;
