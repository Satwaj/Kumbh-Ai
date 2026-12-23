import type { FacilityType, Level } from "../api/public";

const levels: Record<Level, { name: string; advice: string }> = {
  low: { name: "Low", advice: "Plenty of room. A good time to go." },
  moderate: { name: "Moderate", advice: "Busy, but people are moving. Keep children close." },
  high: { name: "High", advice: "Very full. Wait, or visit another place first." },
  critical: { name: "Critical", advice: "Do not go there now. Follow the police." },
  no_data: { name: "No data", advice: "We cannot say how full this place is." },
};
const facilities: Record<FacilityType, string> = {
  hospital: "Hospital",
  pharmacy: "Medical store",
  toilet: "Toilet",
  water: "Drinking water",
  food: "Food",
  police: "Police",
  parking: "Parking",
};

/** All public texts. Hindi and Marathi files follow this one once the design is agreed. */
export const en = {
  name: "Kumbh Suraksha",
  nav: { crowd: "Crowd now", nearby: "Nearby", dates: "Snan dates" },
  sos: {
    button: "SOS",
    call: "Call for help",
    title: "Call for help?",
    explain: "We will send your location to the control room. You do not need an account.",
    warning: "This is a student project. In a real emergency, call 112.",
    confirm: "Yes, send help",
    cancel: "Cancel",
    sending: "Sending your call",
    sent: "The control room has your call",
    sentWithPlace: "Your location was sent. Stay where you are if it is safe.",
    sentWithoutPlace: "We could not read your location. Tell someone near you where you are.",
    failed: "Your call was not sent",
    retry: "Try again",
    close: "Close",
  },
  hero: {
    first: "Your way",
    second: "to Ramkund",
    lead: "See how full each ghat is, find a hospital or water close by, and call for help in one tap. For everyone walking to the Nashik Kumbh.",
    action: "See the crowd now",
  },
  crowd: {
    title: "How full is it right now?",
    choose: "Choose a place",
    simulated: "Simulated",
    simulatedHelp: "The Kumbh crowd here is simulated for this project. It is not a real count.",
    full: "of the safe limit",
    people: "people",
    loading: "Reading the crowd",
    failed: "Crowd numbers are not available",
    retry: "Try again",
  },
  nearby: {
    title: "What do you need?",
    from: "Nearest to",
    none: "OpenStreetMap has none marked within 5 km.",
    unnamed: "No name on the map",
    loading: "Looking around",
    failed: "Places are not available",
    map: "Open in Maps",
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
  soon: {
    title: "Going together, coming home together",
    lead: "The engine behind these is ready. Their screens come next.",
    items: [
      { photo: "procession", name: "A safer way to walk", text: "Two routes side by side: the shortest, and the one that keeps away from the crush." },
      { photo: "devotees", name: "Lost and found", text: "Send a photo of someone missing. An officer checks every possible match." },
      { photo: "boats", name: "Family Guard", text: "Get a warning when someone in your group has walked too far away." },
      { photo: "kalaram", name: "QR safety band", text: "For children and elders. Whoever finds them can reach the help desk, without seeing your number." },
    ],
  },
  footer: {
    about: "A final-year student project from Nashik. It is not an official Kumbh service.",
    emergency: "Real emergency? Call 112.",
    map: "Places and roads: © OpenStreetMap contributors",
    photos: "Photo credits",
    changed: "Photos were cropped. The evening photo of Ramkund was made warmer.",
  },
  levels,
  facilities,
};
