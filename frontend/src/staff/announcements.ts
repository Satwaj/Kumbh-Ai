import type { Language } from "../i18n/useText";

/** Drafts for the loudspeaker. {zone} and {other} are filled with place names in the same language. */
export const announcements = {
  full: {
    name: "Go somewhere else first",
    text: {
      en: "Attention please. {zone} is very full. Please do not go there now. Wait where you are, or go to {other} first.",
      hi: "कृपया ध्यान दें। {zone} पर बहुत भीड़ है। अभी वहाँ न जाएँ। जहाँ हैं वहीं रुकें, या पहले {other} जाएँ।",
      mr: "कृपया लक्ष द्या. {zone} येथे खूप गर्दी आहे. आत्ता तिथे जाऊ नका. आहात तिथेच थांबा, किंवा आधी {other} येथे जा.",
    },
  },
  wait: {
    name: "Wait where you are",
    text: {
      en: "Attention please. {zone} is very full. Please do not go there now. Wait where you are and follow the police.",
      hi: "कृपया ध्यान दें। {zone} पर बहुत भीड़ है। अभी वहाँ न जाएँ। जहाँ हैं वहीं रुकें और पुलिस के निर्देश मानें।",
      mr: "कृपया लक्ष द्या. {zone} येथे खूप गर्दी आहे. आत्ता तिथे जाऊ नका. आहात तिथेच थांबा आणि पोलिसांच्या सूचना पाळा.",
    },
  },
  slow: {
    name: "Walk slowly",
    text: {
      en: "Attention please. {zone} is getting busy. Walk slowly, do not push, and hold children by the hand.",
      hi: "कृपया ध्यान दें। {zone} पर भीड़ बढ़ रही है। धीरे चलें, धक्का न दें, और बच्चों का हाथ पकड़े रखें।",
      mr: "कृपया लक्ष द्या. {zone} येथे गर्दी वाढत आहे. हळू चाला, ढकलाढकली करू नका आणि मुलांचा हात धरून ठेवा.",
    },
  },
  medical: {
    name: "Make way for a medical team",
    text: {
      en: "Attention please. A medical team is on its way to {zone}. Please move to the side and leave the way free.",
      hi: "कृपया ध्यान दें। चिकित्सा दल {zone} आ रहा है। कृपया किनारे हो जाएँ और रास्ता खाली रखें।",
      mr: "कृपया लक्ष द्या. वैद्यकीय पथक {zone} येथे येत आहे. कृपया बाजूला व्हा आणि रस्ता मोकळा ठेवा.",
    },
  },
  missing: {
    name: "Someone is missing",
    text: {
      en: "Attention please, everyone at {zone}. If someone from your family is missing, stay calm and tell the nearest police officer.",
      hi: "{zone} पर मौजूद सभी लोग कृपया ध्यान दें। यदि आपके परिवार का कोई सदस्य बिछड़ गया है, तो घबराएँ नहीं और पास के पुलिसकर्मी को बताएँ।",
      mr: "{zone} येथील सर्वांनी कृपया लक्ष द्या. तुमच्या कुटुंबातील कोणी हरवले असेल, तर घाबरू नका आणि जवळच्या पोलिसांना सांगा.",
    },
  },
  calm: {
    name: "The way is clear again",
    text: {
      en: "Attention please. The crowd at {zone} is moving well again. You may go there now. Thank you for waiting.",
      hi: "कृपया ध्यान दें। {zone} पर भीड़ अब सामान्य है। आप वहाँ जा सकते हैं। प्रतीक्षा के लिए धन्यवाद।",
      mr: "कृपया लक्ष द्या. {zone} येथील गर्दी आता सामान्य आहे. तुम्ही तिथे जाऊ शकता. थांबल्याबद्दल धन्यवाद.",
    },
  },
} satisfies Record<string, { name: string; text: Record<Language, string> }>;

export type AnnouncementKind = keyof typeof announcements;
