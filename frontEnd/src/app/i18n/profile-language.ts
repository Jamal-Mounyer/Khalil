export function translocoLangFromProfileSetting(language: string | null | undefined): 'en' | 'ar' {
  if (language == null || language === '') {
    return 'en';
  }
  const v = String(language).trim().toLowerCase();
  if (v === 'arabic' || v === 'ar') {
    return 'ar';
  }
  return 'en';
}

export function applyDocumentLangDir(lang: 'en' | 'ar'): void {
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
}

export function profileSettingFromTranslocoLang(lang: 'en' | 'ar'): 'English' | 'Arabic' {
  return lang === 'ar' ? 'Arabic' : 'English';
}
