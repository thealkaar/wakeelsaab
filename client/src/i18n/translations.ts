import { LanguageMode } from '../types/legal';

export interface UIStrings {
  tagline: string;
  navReview: string;
  navAsk: string;
  navLibrary: string;
  liveMode: string;
  mockMode: string;
  connecting: string;
  liveModeHint: string;
  mockModeHint: string;
  heroTitle: string;
  heroSubtitle: string;
  disclaimerTitle: string;
  disclaimerBody: string;
  privacyBadge: string;
  uploadTab: string;
  pasteTab: string;
  uploadTitle: string;
  uploadHint: string;
  uploadUnsupported: string;
  uploadTooLarge: string;
  browseButton: string;
  cameraButton: string;
  analyzing: string;
  pasteTitle: string;
  pasteHint: string;
  pastePlaceholder: string;
  pasteTooShort: string;
  pasteButton: string;
  clearSession: string;
  wipeShort: string;
  wiping: string;
  summaryTitle: string;
  partiesTitle: string;
  senderLabel: string;
  recipientLabel: string;
  deadlinesTitle: string;
  redFlagsTitle: string;
  lawsTitle: string;
  checklistTitle: string;
  sourcesTitle: string;
  sourcesSubtitle: string;
  extractionTitle: string;
  noSources: string;
  pageLabel: string;
  sourceStatute: string;
  sourceQa: string;
  sourceDocument: string;
  statusCurrent: string;
  statusRepealed: string;
  statusReference: string;
  chatTitle: string;
  chatSubtitle: string;
  chatPlaceholder: string;
  chatEmpty: string;
  thinking: string;
  openDraftButton: string;
  quickChips: string[];
  tabAnalysis: string;
  tabAssistant: string;
  askTitle: string;
  askSubtitle: string;
  askPlaceholder: string;
  askEmpty: string;
  askChips: string[];
  newChat: string;
  draftModalTitle: string;
  draftTypeLabel: string;
  draftInstructionsLabel: string;
  draftInstructionsPlaceholder: string;
  draftGenerate: string;
  draftGenerating: string;
  draftReady: string;
  draftEmpty: string;
  copyText: string;
  copiedText: string;
  downloadTxt: string;
  close: string;
  libraryTitle: string;
  librarySubtitle: string;
  librarySearchPlaceholder: string;
  librarySearchButton: string;
  librarySearching: string;
  libraryNoResults: string;
  libraryActsTitle: string;
  libraryStatsChunks: string;
  libraryStatsActs: string;
  libraryStatsQa: string;
  libraryStatsBuilt: string;
  libraryFilterAll: string;
  libraryFilterEnglish: string;
  libraryFilterHindi: string;
  libraryFilterCurrent: string;
  libraryFilterRepealed: string;
  libraryNoActs: string;
  libraryResultsTitle: string;
  libraryTry: string;
  errorGeneric: string;
  sessionExpired: string;
  wipeDone: string;
  apiOffline: string;
  retry: string;
  footerNote: string;
  privacyNote: string;
  sourcesCount: string;
}

export const TRANSLATIONS: Record<LanguageMode, UIStrings> = {
  en: {
    tagline: 'Educational Legal Information & Document Simplifier (India)',
    navReview: 'Document Review',
    navAsk: 'Ask Legal AI',
    navLibrary: 'Law Library',
    liveMode: 'Live AI',
    mockMode: 'Retrieval Preview',
    connecting: 'Connecting…',
    liveModeHint: 'Gemini AI is active for analysis and chat.',
    mockModeHint: 'No API key detected: grounded retrieval preview mode is active. Add GEMINI_API_KEY for live AI.',
    heroTitle: 'Understand any Indian legal document in plain language.',
    heroSubtitle:
      'Upload a court summons, landlord notice, bank recovery letter, cheque-bounce notice, or police notice (BNS/BNSS). Get risk highlights, deadlines, relevant laws, and next steps in seconds.',
    disclaimerTitle: 'Educational Information Only (Section 29, Advocates Act, 1961)',
    disclaimerBody:
      'WakeelSaab provides educational legal information and document simplification — NOT formal legal advice or representation. Uploaded files are processed transiently in memory and can be wiped instantly.',
    privacyBadge: 'Zero-Retention Memory Processing',
    uploadTab: 'Upload file',
    pasteTab: 'Paste text',
    uploadTitle: 'Drop your legal document here',
    uploadHint: 'Supports PDF, PNG, JPG, WEBP, or TXT up to 15 MB. Scanned PDFs and photos use OCR/vision when available.',
    uploadUnsupported: 'Unsupported format. Please upload PDF, PNG, JPG, WEBP, or TXT.',
    uploadTooLarge: 'File exceeds the 15 MB limit.',
    browseButton: 'Choose File',
    cameraButton: 'Use Camera',
    analyzing: 'Analyzing document & checking Indian statutes…',
    pasteTitle: 'Paste a notice, clause, or message',
    pasteHint: 'Paste at least a few lines. Do not include passwords, OTPs, or unnecessary personal identifiers.',
    pastePlaceholder: 'Paste the legal notice, contract clause, or court document text here…',
    pasteTooShort: 'Please paste at least a few lines (20 characters or more).',
    pasteButton: 'Analyze Pasted Text',
    clearSession: 'Wipe Session & Delete Document',
    wipeShort: 'Wipe',
    wiping: 'Wiping…',
    summaryTitle: 'Plain-Language Summary',
    partiesTitle: 'Parties Involved',
    senderLabel: 'Sender / Authority',
    recipientLabel: 'Recipient',
    deadlinesTitle: 'Critical Deadlines & Timeline',
    redFlagsTitle: 'Red Flags & Risk Clauses',
    lawsTitle: 'Relevant Indian Laws',
    checklistTitle: 'Actionable Next-Steps Checklist',
    sourcesTitle: 'Grounded Sources & Citations',
    sourcesSubtitle: 'These retrieved provisions and Q&A references support the analysis above.',
    extractionTitle: 'Extraction Details',
    noSources: 'No law-library sources were retrieved for this document.',
    pageLabel: 'Page',
    sourceStatute: 'Statute',
    sourceQa: 'Q&A reference',
    sourceDocument: 'Your document',
    statusCurrent: 'Current law',
    statusRepealed: 'Repealed / old law',
    statusReference: 'Reference',
    chatTitle: 'Further Assistant (Document-Grounded)',
    chatSubtitle: 'Ask about deadlines, risks, clauses, or next steps.',
    chatPlaceholder: 'Ask a follow-up question about this document…',
    chatEmpty: 'Select a quick question above or ask anything about deadlines, clauses, or next steps.',
    thinking: 'WakeelSaab is reviewing the document and law library…',
    openDraftButton: 'Generate Reply / Draft Template',
    quickChips: [
      'What happens if I ignore or miss the deadline?',
      'What documents should I collect before meeting a lawyer?',
      'Draft a polite acknowledgment / time-extension reply',
      'Explain the legal sections mentioned in simple terms',
    ],
    tabAnalysis: 'Document Analysis',
    tabAssistant: 'Ask about Document',
    askTitle: 'Ask a legal question',
    askSubtitle: 'Get educational answers grounded in Indian statutes and the WakeelSaab Q&A corpus. No document upload required.',
    askPlaceholder: 'Ask about BNS, BNSS, consumer law, RTI, rent, cheque bounce, or any Indian legal topic…',
    askEmpty: 'Ask a question above, or pick a suggested topic to see grounded references from the law library.',
    askChips: [
      'What is the punishment for cheating under BNS?',
      'How do I file a consumer complaint for a defective product?',
      'What is the 15-day notice rule for a bounced cheque?',
      'What is the time limit for an RTI first appeal?',
    ],
    newChat: 'New chat',
    draftModalTitle: 'Editable Legal Draft Template',
    draftTypeLabel: 'Draft type',
    draftInstructionsLabel: 'Instructions (optional)',
    draftInstructionsPlaceholder: 'Add key facts, dates, amounts, or the tone you want…',
    draftGenerate: 'Generate Draft',
    draftGenerating: 'Generating draft…',
    draftReady: 'Draft ready',
    draftEmpty: 'Choose a draft type and generate an educational template. Fill every bracketed placeholder before use.',
    copyText: 'Copy Text',
    copiedText: 'Copied!',
    downloadTxt: 'Download .txt',
    close: 'Close',
    libraryTitle: 'Indian Law Library',
    librarySubtitle: 'Search the statutes and Q&A corpus loaded into WakeelSaab. Citations come from the local index, not from the open internet.',
    librarySearchPlaceholder: 'Search e.g. section 138 cheque, BNS cheating, RTI appeal, tenant eviction…',
    librarySearchButton: 'Search',
    librarySearching: 'Searching the law library…',
    libraryNoResults: 'No matching provisions found. Try different keywords or a section number.',
    libraryActsTitle: 'Acts & Codes in the Corpus',
    libraryStatsChunks: 'Indexed chunks',
    libraryStatsActs: 'Act files',
    libraryStatsQa: 'Q&A pairs',
    libraryStatsBuilt: 'Index built',
    libraryFilterAll: 'All',
    libraryFilterEnglish: 'English',
    libraryFilterHindi: 'हिंदी',
    libraryFilterCurrent: 'Current law',
    libraryFilterRepealed: 'Repealed / old',
    libraryNoActs: 'No acts match this filter.',
    libraryResultsTitle: 'Search Results',
    libraryTry: 'Try:',
    errorGeneric: 'Something went wrong. Please try again.',
    sessionExpired: 'Your session expired or was wiped. Please upload the document again.',
    wipeDone: 'Session wiped. Document text, chunks, and chat history have been cleared.',
    apiOffline: 'Backend not reachable. Start the FastAPI server on port 8000.',
    retry: 'Retry',
    footerNote: 'WakeelSaab · Educational legal information only · Not legal advice or representation.',
    privacyNote: 'In-memory processing · 30-minute session TTL · 1-click privacy wipe',
    sourcesCount: 'Sources',
  },
  hi: {
    tagline: 'शैक्षिक कानूनी जानकारी और दस्तावेज़ सरलीकरण (भारत)',
    navReview: 'दस्तावेज़ समीक्षा',
    navAsk: 'कानूनी AI से पूछें',
    navLibrary: 'कानून पुस्तकालय',
    liveMode: 'लाइव AI',
    mockMode: 'रिट्रीवल प्रीव्यू',
    connecting: 'कनेक्ट हो रहा है…',
    liveModeHint: 'विश्लेषण और चैट के लिए Gemini AI सक्रिय है।',
    mockModeHint: 'API कुंजी नहीं मिली: ग्राउंडेड रिट्रीवल प्रीव्यू मोड सक्रिय है। लाइव AI के लिए GEMINI_API_KEY जोड़ें।',
    heroTitle: 'किसी भी भारतीय कानूनी दस्तावेज़ को सरल भाषा में समझें।',
    heroSubtitle:
      'कोर्ट समन, मकान मालिक का नोटिस, बैंक रिकवरी पत्र, चेक बाउंस नोटिस, या पुलिस नोटिस (BNS/BNSS) अपलोड करें। कुछ ही सेकंड में जोखिम, समय-सीमा, संबंधित कानून और अगले कदम जानें।',
    disclaimerTitle: 'केवल शैक्षिक जानकारी (अधिवक्ता अधिनियम, 1961 की धारा 29)',
    disclaimerBody:
      'WakeelSaab केवल शैक्षिक कानूनी जानकारी और दस्तावेज़ सरलीकरण प्रदान करता है — औपचारिक कानूनी सलाह या प्रतिनिधित्व नहीं। अपलोड की गई फ़ाइलें अस्थायी रूप से मेमोरी में प्रोसेस होती हैं और तुरंत मिटाई जा सकती हैं।',
    privacyBadge: 'शून्य-संग्रहण (Zero-Retention) मेमोरी प्रोसेसिंग',
    uploadTab: 'फ़ाइल अपलोड करें',
    pasteTab: 'टेक्स्ट पेस्ट करें',
    uploadTitle: 'अपना कानूनी दस्तावेज़ यहाँ डालें',
    uploadHint: 'PDF, PNG, JPG, WEBP या TXT (अधिकतम 15 MB)। स्कैन PDF और फ़ोटो के लिए उपलब्ध होने पर OCR/विज़न उपयोग होता है।',
    uploadUnsupported: 'असमर्थित फ़ॉर्मेट। कृपया PDF, PNG, JPG, WEBP या TXT अपलोड करें।',
    uploadTooLarge: 'फ़ाइल 15 MB की सीमा से बड़ी है।',
    browseButton: 'फ़ाइल चुनें',
    cameraButton: 'कैमरा उपयोग करें',
    analyzing: 'दस्तावेज़ का विश्लेषण और भारतीय कानूनों की जांच हो रही है…',
    pasteTitle: 'नोटिस, क्लॉज़ या संदेश पेस्ट करें',
    pasteHint: 'कम से कम कुछ पंक्तियाँ पेस्ट करें। पासवर्ड, OTP या अनावश्यक व्यक्तिगत जानकारी शामिल न करें।',
    pastePlaceholder: 'कानूनी नोटिस, अनुबंध क्लॉज़, या कोर्ट दस्तावेज़ का टेक्स्ट यहाँ पेस्ट करें…',
    pasteTooShort: 'कृपया कम से कम कुछ पंक्तियाँ (20 अक्षर या अधिक) पेस्ट करें।',
    pasteButton: 'पेस्ट किए टेक्स्ट का विश्लेषण करें',
    clearSession: 'सत्र मिटाएं और दस्तावेज़ हटाएं',
    wipeShort: 'मिटाएं',
    wiping: 'मिटाया जा रहा है…',
    summaryTitle: 'सरल भाषा में सारांश',
    partiesTitle: 'संबंधित पक्ष',
    senderLabel: 'भेजने वाला / प्राधिकरण',
    recipientLabel: 'प्राप्तकर्ता',
    deadlinesTitle: 'महत्वपूर्ण समय-सीमा',
    redFlagsTitle: 'खतरे के संकेत (Red Flags)',
    lawsTitle: 'संबंधित भारतीय कानून',
    checklistTitle: 'अगले कदमों की चेकलिस्ट',
    sourcesTitle: 'ग्राउंडेड स्रोत और संदर्भ',
    sourcesSubtitle: 'ऊपर दिए विश्लेषण को इन प्रावधानों और Q&A संदर्भों से समर्थन मिलता है।',
    extractionTitle: 'एक्सट्रैक्शन विवरण',
    noSources: 'इस दस्तावेज़ के लिए कानून-पुस्तकालय से कोई स्रोत नहीं मिला।',
    pageLabel: 'पृष्ठ',
    sourceStatute: 'कानून',
    sourceQa: 'Q&A संदर्भ',
    sourceDocument: 'आपका दस्तावेज़',
    statusCurrent: 'वर्तमान कानून',
    statusRepealed: 'निरस्त / पुराना कानून',
    statusReference: 'संदर्भ',
    chatTitle: 'आगे के प्रश्न (दस्तावेज़ आधारित)',
    chatSubtitle: 'समय-सीमा, जोखिम, क्लॉज़ या अगले कदमों के बारे में पूछें।',
    chatPlaceholder: 'इस दस्तावेज़ के बारे में आगे का प्रश्न पूछें…',
    chatEmpty: 'ऊपर से कोई त्वरित प्रश्न चुनें या समय-सीमा, क्लॉज़ या अगले कदमों के बारे में कुछ भी पूछें।',
    thinking: 'WakeelSaab दस्तावेज़ और कानून पुस्तकालय देख रहा है…',
    openDraftButton: 'जवाब / ड्राफ्ट टेम्पलेट बनाएं',
    quickChips: [
      'अगर मैं समय-सीमा चूक जाऊं या अनदेखा करूं तो क्या होगा?',
      'वकील से मिलने से पहले कौन-से दस्तावेज़ इकट्ठा करूं?',
      'विनम्र पावती / समय बढ़ाने का जवाब ड्राफ्ट करें',
      'इसमें लिखी कानूनी धाराओं को सरल भाषा में समझाएं',
    ],
    tabAnalysis: 'दस्तावेज़ विश्लेषण',
    tabAssistant: 'दस्तावेज़ के बारे में पूछें',
    askTitle: 'कानूनी प्रश्न पूछें',
    askSubtitle: 'भारतीय कानूनों और WakeelSaab Q&A कॉर्पस पर आधारित शैक्षिक उत्तर पाएं। दस्तावेज़ अपलोड करने की ज़रूरत नहीं।',
    askPlaceholder: 'BNS, BNSS, उपभोक्ता कानून, RTI, किराया, चेक बाउंस, या किसी भी भारतीय कानूनी विषय पर पूछें…',
    askEmpty: 'ऊपर प्रश्न पूछें, या सुझाए गए विषय पर क्लिक करके कानून पुस्तकालय से ग्राउंडेड संदर्भ देखें।',
    askChips: [
      'BNS के तहत धोखाधड़ी की सज़ा क्या है?',
      'खराब उत्पाद के लिए उपभोक्ता शिकायत कैसे दायर करें?',
      'बाउंस चेक के लिए 15 दिन का नोटिस नियम क्या है?',
      'RTI प्रथम अपील की समय-सीमा क्या है?',
    ],
    newChat: 'नई चैट',
    draftModalTitle: 'संपादन योग्य कानूनी ड्राफ्ट टेम्पलेट',
    draftTypeLabel: 'ड्राफ्ट प्रकार',
    draftInstructionsLabel: 'निर्देश (वैकल्पिक)',
    draftInstructionsPlaceholder: 'मुख्य तथ्य, तारीखें, राशि, या चाहा गया लहजा लिखें…',
    draftGenerate: 'ड्राफ्ट बनाएं',
    draftGenerating: 'ड्राफ्ट बन रहा है…',
    draftReady: 'ड्राफ्ट तैयार है',
    draftEmpty: 'ड्राफ्ट प्रकार चुनें और शैक्षिक टेम्पलेट बनाएं। उपयोग से पहले हर ब्रैकेट प्लेसहोल्डर भरें।',
    copyText: 'टेक्स्ट कॉपी करें',
    copiedText: 'कॉपी हो गया!',
    downloadTxt: '.txt डाउनलोड करें',
    close: 'बंद करें',
    libraryTitle: 'भारतीय कानून पुस्तकालय',
    librarySubtitle: 'WakeelSaab में लोड किए गए कानूनों और Q&A कॉर्पस में खोजें। संदर्भ स्थानीय इंडेक्स से आते हैं, इंटरनेट से नहीं।',
    librarySearchPlaceholder: 'खोजें जैसे section 138 cheque, BNS cheating, RTI appeal, tenant eviction…',
    librarySearchButton: 'खोजें',
    librarySearching: 'कानून पुस्तकालय में खोज हो रही है…',
    libraryNoResults: 'कोई मेल खाता प्रावधान नहीं मिला। दूसरे शब्द या धारा संख्या आज़माएं।',
    libraryActsTitle: 'कॉर्पस में शामिल अधिनियम और संहिताएं',
    libraryStatsChunks: 'इंडेक्स्ड चंक्स',
    libraryStatsActs: 'अधिनियम फ़ाइलें',
    libraryStatsQa: 'Q&A जोड़े',
    libraryStatsBuilt: 'इंडेक्स बना',
    libraryFilterAll: 'सभी',
    libraryFilterEnglish: 'English',
    libraryFilterHindi: 'हिंदी',
    libraryFilterCurrent: 'वर्तमान कानून',
    libraryFilterRepealed: 'निरस्त / पुराना',
    libraryNoActs: 'इस फ़िल्टर से कोई अधिनियम मेल नहीं खाता।',
    libraryResultsTitle: 'खोज परिणाम',
    libraryTry: 'आज़माएं:',
    errorGeneric: 'कुछ गलत हो गया। कृपया फिर कोशिश करें।',
    sessionExpired: 'आपका सत्र समाप्त या मिटा दिया गया। कृपया दस्तावेज़ फिर से अपलोड करें।',
    wipeDone: 'सत्र मिटा दिया गया। दस्तावेज़ टेक्स्ट, चंक्स और चैट इतिहास साफ़ हो गए हैं।',
    apiOffline: 'बैकएंड से संपर्क नहीं हो रहा। FastAPI सर्वर पोर्ट 8000 पर शुरू करें।',
    retry: 'फिर कोशिश करें',
    footerNote: 'WakeelSaab · केवल शैक्षिक कानूनी जानकारी · कानूनी सलाह या प्रतिनिधित्व नहीं।',
    privacyNote: 'मेमोरी में प्रोसेसिंग · 30 मिनट सत्र TTL · 1-क्लिक प्राइवेसी वाइप',
    sourcesCount: 'स्रोत',
  },
  hinglish: {
    tagline: 'Educational Legal Info & Document Simplifier (India)',
    navReview: 'Document Review',
    navAsk: 'Ask Legal AI',
    navLibrary: 'Law Library',
    liveMode: 'Live AI',
    mockMode: 'Retrieval Preview',
    connecting: 'Connect ho raha hai…',
    liveModeHint: 'Analysis aur chat ke liye Gemini AI active hai.',
    mockModeHint: 'API key nahi mili: grounded retrieval preview mode active hai. Live AI ke liye GEMINI_API_KEY add karein.',
    heroTitle: 'Kisi bhi Indian legal document ko simple bhasha mein samjhein.',
    heroSubtitle:
      'Court summons, landlord notice, bank recovery letter, cheque-bounce notice, ya police notice (BNS/BNSS) upload karein. Seconds mein risk highlights, deadlines, relevant laws aur next steps paayein.',
    disclaimerTitle: 'Sirf Educational Info (Section 29, Advocates Act, 1961)',
    disclaimerBody:
      'WakeelSaab educational legal information aur document simplification deta hai — formal legal advice ya representation nahi. Uploaded files memory mein transiently process hote hain aur instantly wipe ho sakte hain.',
    privacyBadge: 'Zero-Retention Memory Processing',
    uploadTab: 'File upload karein',
    pasteTab: 'Text paste karein',
    uploadTitle: 'Apna legal document yahan drop karein',
    uploadHint: 'PDF, PNG, JPG, WEBP, ya TXT up to 15 MB. Scanned PDF aur photos ke liye available hone par OCR/vision use hota hai.',
    uploadUnsupported: 'Unsupported format. Please PDF, PNG, JPG, WEBP, ya TXT upload karein.',
    uploadTooLarge: 'File 15 MB limit se badi hai.',
    browseButton: 'File Chunein',
    cameraButton: 'Camera Use Karein',
    analyzing: 'Document analyze ho raha hai aur Indian laws check kiye ja rahe hain…',
    pasteTitle: 'Notice, clause, ya message paste karein',
    pasteHint: 'Kam se kam kuch lines paste karein. Passwords, OTPs, ya unnecessary personal identifiers include na karein.',
    pastePlaceholder: 'Legal notice, contract clause, ya court document ka text yahan paste karein…',
    pasteTooShort: 'Please kam se kam kuch lines (20 characters ya zyada) paste karein.',
    pasteButton: 'Pasted Text Analyze Karein',
    clearSession: 'Session Wipe & Document Delete Karein',
    wipeShort: 'Wipe',
    wiping: 'Wipe ho raha hai…',
    summaryTitle: 'Simple Bhasha Mein Summary',
    partiesTitle: 'Parties Involved',
    senderLabel: 'Sender / Authority',
    recipientLabel: 'Recipient',
    deadlinesTitle: 'Critical Deadlines & Timeline',
    redFlagsTitle: 'Red Flags & Risk Clauses',
    lawsTitle: 'Relevant Indian Laws',
    checklistTitle: 'Actionable Next-Steps Checklist',
    sourcesTitle: 'Grounded Sources & Citations',
    sourcesSubtitle: 'Upar diye analysis ko in provisions aur Q&A references se support milta hai.',
    extractionTitle: 'Extraction Details',
    noSources: 'Is document ke liye law library se koi source nahi mila.',
    pageLabel: 'Page',
    sourceStatute: 'Statute',
    sourceQa: 'Q&A reference',
    sourceDocument: 'Aapka document',
    statusCurrent: 'Current law',
    statusRepealed: 'Repealed / old law',
    statusReference: 'Reference',
    chatTitle: 'Further Assistant (Document-Grounded)',
    chatSubtitle: 'Deadlines, risks, clauses, ya next steps ke baare mein poochein.',
    chatPlaceholder: 'Is document ke baare mein follow-up question poochein…',
    chatEmpty: 'Upar se quick question chunein ya deadlines, clauses, ya next steps ke baare mein kuch bhi poochein.',
    thinking: 'WakeelSaab document aur law library review kar raha hai…',
    openDraftButton: 'Reply / Draft Template Banayein',
    quickChips: [
      'Agar main deadline miss kar doon ya ignore karoon toh kya hoga?',
      'Lawyer se milne se pehle kaunse documents collect karne chahiye?',
      'Ek polite acknowledgment / time-extension reply draft karein',
      'Mentioned legal sections ko simple terms mein samjhayein',
    ],
    tabAnalysis: 'Document Analysis',
    tabAssistant: 'Document se Poochein',
    askTitle: 'Legal question poochein',
    askSubtitle: 'Indian statutes aur WakeelSaab Q&A corpus par grounded educational answers paayein. Document upload ki zaroorat nahi.',
    askPlaceholder: 'BNS, BNSS, consumer law, RTI, rent, cheque bounce, ya kisi bhi Indian legal topic par poochein…',
    askEmpty: 'Upar question poochein, ya suggested topic par click karke law library se grounded references dekhein.',
    askChips: [
      'BNS ke tahat cheating ki punishment kya hai?',
      'Defective product ke liye consumer complaint kaise file karein?',
      'Bounced cheque ke liye 15-day notice rule kya hai?',
      'RTI first appeal ki time limit kya hai?',
    ],
    newChat: 'New chat',
    draftModalTitle: 'Editable Legal Draft Template',
    draftTypeLabel: 'Draft type',
    draftInstructionsLabel: 'Instructions (optional)',
    draftInstructionsPlaceholder: 'Key facts, dates, amounts, ya desired tone likhein…',
    draftGenerate: 'Generate Draft',
    draftGenerating: 'Draft ban raha hai…',
    draftReady: 'Draft ready',
    draftEmpty: 'Draft type chunein aur educational template generate karein. Use se pehle har bracketed placeholder bharein.',
    copyText: 'Copy Text',
    copiedText: 'Copied!',
    downloadTxt: 'Download .txt',
    close: 'Close',
    libraryTitle: 'Indian Law Library',
    librarySubtitle: 'WakeelSaab mein loaded statutes aur Q&A corpus mein search karein. Citations local index se aate hain, open internet se nahi.',
    librarySearchPlaceholder: 'Search karein jaise section 138 cheque, BNS cheating, RTI appeal, tenant eviction…',
    librarySearchButton: 'Search',
    librarySearching: 'Law library mein search ho raha hai…',
    libraryNoResults: 'Koi matching provision nahi mila. Different keywords ya section number try karein.',
    libraryActsTitle: 'Corpus Mein Acts & Codes',
    libraryStatsChunks: 'Indexed chunks',
    libraryStatsActs: 'Act files',
    libraryStatsQa: 'Q&A pairs',
    libraryStatsBuilt: 'Index built',
    libraryFilterAll: 'All',
    libraryFilterEnglish: 'English',
    libraryFilterHindi: 'हिंदी',
    libraryFilterCurrent: 'Current law',
    libraryFilterRepealed: 'Repealed / old',
    libraryNoActs: 'Is filter se koi act match nahi karta.',
    libraryResultsTitle: 'Search Results',
    libraryTry: 'Try karein:',
    errorGeneric: 'Kuch galat ho gaya. Please phir try karein.',
    sessionExpired: 'Aapka session expire ya wipe ho gaya. Please document phir upload karein.',
    wipeDone: 'Session wipe ho gaya. Document text, chunks aur chat history clear ho gaye.',
    apiOffline: 'Backend reachable nahi hai. FastAPI server port 8000 par start karein.',
    retry: 'Retry',
    footerNote: 'WakeelSaab · Sirf educational legal information · Legal advice ya representation nahi.',
    privacyNote: 'In-memory processing · 30-minute session TTL · 1-click privacy wipe',
    sourcesCount: 'Sources',
  },
};
