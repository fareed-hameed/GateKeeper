const LANGS = {
    en: { dir: 'ltr', label: 'EN', name: 'English' },
    ar: { dir: 'rtl', label: 'ع', name: 'العربية' },
    ur: { dir: 'rtl', label: 'اُ', name: 'اردو' },
    hi: { dir: 'ltr', label: 'हि', name: 'हिन्दी' },
    bn: { dir: 'ltr', label: 'বা', name: 'বাংলা' },
};

const T = {
    en: {
        // Gate page
        enter_code: 'Enter your code',
        access_code: 'Access code',
        main_gate: 'Main gate',
        checking: 'Checking',
        one_moment: 'One moment',
        open: 'Open',
        gate_open: 'Gate is open',
        code_refused: 'Code not accepted',
        check_code: 'Check the code and try again',
        try_again: 'Try again',
        wait_moment: 'Please wait a few seconds',
        please_wait: 'Please wait',
        opening: 'Opening',
        open_delay: 'Wait before showing "Open" (milliseconds)',
        open_delay_help: 'Counted from the moment the gate confirms. 2000 = 2 seconds.',
        save: 'Save',
        saved: 'Saved',
        save_failed: 'Not saved',
        too_many_tries: 'Too many tries',
        try_later: 'Please try again later',
        gate_failed: 'Gate did not open',
        please_retry: 'Please try again',
        no_connection: 'No connection',
        clear: 'Clear',
        already_enrolled: 'This device is already registered',
        pressed_again: 'Pressed again too soon',
        copy_failed: 'Copy failed',
        invites_active: 'Active',
        invites_ended: 'Ended',
        invites_older: 'Older',
        ends: 'Ends',
        no_active_invites: 'No active links',
        no_invites_here: 'Nothing here',
        trigger: 'Open gate',
        invalid_code: 'Invalid code',
        daily_limit: 'Daily limit reached',
        window_expired: 'Access window has expired',
        network_error: 'Network error. Please try again.',
        trusted_device: 'This device is trusted',
        command_center: 'Command Center',
        // Admin page
        admin_enrollment: 'Admin Enrollment',
        enter_master_pin: 'Enter the master PIN',
        master_pin: 'Master PIN',
        device_name: 'Device name (e.g. My Phone)',
        view_codes: 'View Codes',
        enroll_device: 'Enroll This Device',
        enroll_and_view: 'Enroll & View',
        todays_code: "Today's Access Code",
        upcoming_codes: 'Upcoming Codes (7 Days)',
        today: 'Today',
        sys_config: 'System Configuration',
        max_triggers: 'Max triggers/device/day',
        access_window: 'Access window',
        daily_reset: 'Daily reset',
        code_digits: 'Code digits',
        action: 'Action',
        enrolled_devices: 'Enrolled Devices',
        no_devices: 'No devices enrolled',
        super_admin: 'Super Admin',
        admin: 'Admin',
        you: 'You',
        remove: 'Remove',
        invite_links: 'Invite Links',
        invite_label: 'Label (e.g. Mom\'s Phone)',
        generate_invite: 'Generate Invite Link',
        share_link: 'Share this link:',
        copy_link: 'Copy Link',
        copied: 'Copied!',
        copy_code: 'Copy Code',
        revoke: 'Revoke',
        expired: 'Expired',
        used: 'Used',
        revoked: 'Revoked',
        activity_log: 'Activity Log',
        no_activity: 'No recent activity',
        triggered: 'Triggered',
        identifying: 'Identifying device...',
        access_codes: 'Access Codes',
        invalid_pin: 'Invalid PIN',
        remove_confirm: 'Remove this device?',
        revoke_confirm: 'Revoke this invite?',
        // Enroll page
        device_enrollment: 'Device Enrollment',
        invited_to_join: "You've been invited to join AEGIS",
        your_name: 'Your name or device name',
        register_device: 'Register Device',
        registered_ok: 'Device registered successfully. You can now use the access code or bypass on the main page.',
        go_to_aegis: 'Go to AEGIS',
        invalid_invite: 'Invalid invite',
    },
    ar: {
        enter_code: 'أدخل رمز الوصول',
        access_code: 'رمز الدخول',
        main_gate: 'البوابة الرئيسية',
        checking: 'جاري التحقق',
        one_moment: 'لحظة من فضلك',
        open: 'مفتوحة',
        gate_open: 'البوابة مفتوحة',
        code_refused: 'لم يُقبل الرمز',
        check_code: 'تأكد من الرمز وحاول مرة أخرى',
        try_again: 'حاول مجددًا',
        wait_moment: 'انتظر بضع ثوانٍ',
        please_wait: 'يرجى الانتظار',
        opening: 'جاري الفتح',
        open_delay: 'الانتظار قبل إظهار "مفتوحة" (مللي ثانية)',
        open_delay_help: 'يُحسب من لحظة تأكيد البوابة. 2000 = ثانيتان.',
        save: 'حفظ',
        saved: 'تم الحفظ',
        save_failed: 'لم يُحفظ',
        too_many_tries: 'محاولات كثيرة',
        try_later: 'حاول مرة أخرى لاحقًا',
        gate_failed: 'لم تُفتح البوابة',
        please_retry: 'حاول مرة أخرى',
        no_connection: 'لا يوجد اتصال',
        clear: 'مسح',
        already_enrolled: 'هذا الجهاز مسجل بالفعل',
        pressed_again: 'ضغط متكرر بسرعة',
        copy_failed: 'تعذر النسخ',
        invites_active: 'نشطة',
        invites_ended: 'منتهية',
        invites_older: 'أقدم',
        ends: 'تنتهي',
        no_active_invites: 'لا توجد روابط نشطة',
        no_invites_here: 'لا يوجد شيء هنا',
        trigger: 'فتح البوابة',
        invalid_code: 'رمز غير صالح',
        daily_limit: 'تم بلوغ الحد اليومي',
        window_expired: 'انتهت نافذة الوصول',
        network_error: 'خطأ في الشبكة. حاول مرة أخرى.',
        trusted_device: 'تم اكتشاف جهاز مسجل',
        command_center: 'مركز التحكم',
        admin_enrollment: 'تسجيل المسؤول',
        enter_master_pin: 'أدخل رمز المسؤول',
        master_pin: 'رمز المسؤول',
        device_name: 'اسم الجهاز (مثال: هاتفي)',
        view_codes: 'عرض الرموز',
        enroll_device: 'تسجيل هذا الجهاز',
        enroll_and_view: 'تسجيل وعرض',
        todays_code: 'رمز اليوم',
        upcoming_codes: 'الرموز القادمة (٧ أيام)',
        today: 'اليوم',
        sys_config: 'إعدادات النظام',
        max_triggers: 'الحد الأقصى/جهاز/يوم',
        access_window: 'نافذة الوصول',
        daily_reset: 'إعادة التعيين اليومي',
        code_digits: 'عدد الأرقام',
        action: 'الإجراء',
        enrolled_devices: 'الأجهزة المسجلة',
        no_devices: 'لا توجد أجهزة مسجلة',
        super_admin: 'مسؤول أعلى',
        admin: 'مسؤول',
        you: 'أنت',
        remove: 'إزالة',
        invite_links: 'روابط الدعوة',
        invite_label: 'التسمية (مثال: هاتف أمي)',
        generate_invite: 'إنشاء رابط دعوة',
        share_link: 'شارك هذا الرابط:',
        copy_link: 'نسخ الرابط',
        copied: 'تم النسخ!',
        copy_code: 'نسخ الرمز',
        revoke: 'إلغاء',
        expired: 'منتهي',
        used: 'مستخدم',
        revoked: 'ملغى',
        activity_log: 'سجل النشاط',
        no_activity: 'لا يوجد نشاط حديث',
        triggered: 'تم التنفيذ',
        identifying: 'جاري تحديد الجهاز...',
        access_codes: 'رموز الوصول',
        invalid_pin: 'رمز غير صالح',
        remove_confirm: 'إزالة هذا الجهاز؟',
        revoke_confirm: 'إلغاء هذه الدعوة؟',
        device_enrollment: 'تسجيل الجهاز',
        invited_to_join: 'تمت دعوتك للانضمام إلى AEGIS',
        your_name: 'اسمك أو اسم الجهاز',
        register_device: 'تسجيل الجهاز',
        registered_ok: 'تم تسجيل الجهاز بنجاح. يمكنك الآن استخدام رمز الوصول.',
        go_to_aegis: 'الذهاب إلى AEGIS',
        invalid_invite: 'دعوة غير صالحة',
    },
    ur: {
        enter_code: 'رسائی کوڈ درج کریں',
        access_code: 'رسائی کوڈ',
        main_gate: 'مرکزی گیٹ',
        checking: 'جانچ ہو رہی ہے',
        one_moment: 'ایک لمحہ',
        open: 'کھلا ہے',
        gate_open: 'گیٹ کھل گیا',
        code_refused: 'کوڈ قبول نہیں ہوا',
        check_code: 'کوڈ دیکھ کر دوبارہ کوشش کریں',
        try_again: 'دوبارہ کوشش',
        wait_moment: 'چند سیکنڈ انتظار کریں',
        please_wait: 'براہ کرم انتظار کریں',
        opening: 'کھل رہا ہے',
        too_many_tries: 'بہت زیادہ کوششیں',
        try_later: 'کچھ دیر بعد کوشش کریں',
        gate_failed: 'گیٹ نہیں کھلا',
        please_retry: 'دوبارہ کوشش کریں',
        no_connection: 'کنکشن نہیں ہے',
        clear: 'صاف کریں',
        already_enrolled: 'یہ ڈیوائس پہلے سے رجسٹرڈ ہے',
        trigger: 'گیٹ کھولیں',
        invalid_code: 'غلط کوڈ',
        daily_limit: 'روزانہ کی حد پوری ہو گئی',
        window_expired: 'رسائی کا وقت ختم ہو گیا',
        network_error: 'نیٹ ورک میں خرابی۔ دوبارہ کوشش کریں۔',
        trusted_device: 'رجسٹرڈ ڈیوائس کا پتا چلا',
        command_center: 'کمانڈ سینٹر',
        admin_enrollment: 'ایڈمن اندراج',
        enter_master_pin: 'ماسٹر پن درج کریں',
        master_pin: 'ماسٹر پن',
        device_name: 'ڈیوائس کا نام',
        view_codes: 'کوڈ دیکھیں',
        enroll_device: 'یہ ڈیوائس رجسٹر کریں',
        enroll_and_view: 'رجسٹر اور دیکھیں',
        todays_code: 'آج کا کوڈ',
        upcoming_codes: 'آنے والے کوڈ (۷ دن)',
        today: 'آج',
        access_codes: 'رسائی کوڈ',
        invalid_pin: 'غلط پن',
        copy_code: 'کوڈ کاپی کریں',
        copied: 'کاپی ہو گیا!',
        identifying: 'ڈیوائس کی شناخت ہو رہی ہے...',
        device_enrollment: 'ڈیوائس اندراج',
        invited_to_join: 'آپ کو AEGIS میں شامل ہونے کی دعوت دی گئی',
        your_name: 'آپ کا نام یا ڈیوائس کا نام',
        register_device: 'ڈیوائس رجسٹر کریں',
        registered_ok: 'ڈیوائس کامیابی سے رجسٹر ہو گئی۔',
        go_to_aegis: 'AEGIS پر جائیں',
        invalid_invite: 'غلط دعوت',
    },
    hi: {
        enter_code: 'अपना एक्सेस कोड दर्ज करें',
        access_code: 'एक्सेस कोड',
        main_gate: 'मुख्य गेट',
        checking: 'जाँच हो रही है',
        one_moment: 'एक क्षण',
        open: 'खुला है',
        gate_open: 'गेट खुल गया',
        code_refused: 'कोड स्वीकार नहीं हुआ',
        check_code: 'कोड जाँचकर फिर कोशिश करें',
        try_again: 'फिर कोशिश करें',
        wait_moment: 'कुछ सेकंड रुकें',
        please_wait: 'कृपया प्रतीक्षा करें',
        opening: 'खुल रहा है',
        too_many_tries: 'बहुत ज़्यादा कोशिशें',
        try_later: 'थोड़ी देर बाद कोशिश करें',
        gate_failed: 'गेट नहीं खुला',
        please_retry: 'फिर कोशिश करें',
        no_connection: 'कनेक्शन नहीं है',
        clear: 'मिटाएँ',
        already_enrolled: 'यह डिवाइस पहले से पंजीकृत है',
        trigger: 'गेट खोलें',
        invalid_code: 'अमान्य कोड',
        daily_limit: 'दैनिक सीमा पूरी हो गई',
        window_expired: 'एक्सेस विंडो समाप्त हो गई',
        network_error: 'नेटवर्क त्रुटि। कृपया पुनः प्रयास करें।',
        trusted_device: 'पंजीकृत डिवाइस मिला',
        command_center: 'कमांड सेंटर',
        access_codes: 'एक्सेस कोड',
        invalid_pin: 'अमान्य पिन',
        copy_code: 'कोड कॉपी करें',
        copied: 'कॉपी हो गया!',
        identifying: 'डिवाइस की पहचान हो रही है...',
        device_enrollment: 'डिवाइस पंजीकरण',
        invited_to_join: 'आपको AEGIS में शामिल होने के लिए आमंत्रित किया गया है',
        your_name: 'आपका नाम या डिवाइस का नाम',
        register_device: 'डिवाइस पंजीकृत करें',
        registered_ok: 'डिवाइस सफलतापूर्वक पंजीकृत हो गई।',
        go_to_aegis: 'AEGIS पर जाएं',
        invalid_invite: 'अमान्य आमंत्रण',
    },
    bn: {
        enter_code: 'আপনার অ্যাক্সেস কোড লিখুন',
        access_code: 'অ্যাক্সেস কোড',
        main_gate: 'প্রধান গেট',
        checking: 'যাচাই হচ্ছে',
        one_moment: 'এক মুহূর্ত',
        open: 'খোলা',
        gate_open: 'গেট খুলেছে',
        code_refused: 'কোড গ্রহণ হয়নি',
        check_code: 'কোড দেখে আবার চেষ্টা করুন',
        try_again: 'আবার চেষ্টা',
        wait_moment: 'কয়েক সেকেন্ড অপেক্ষা করুন',
        please_wait: 'অনুগ্রহ করে অপেক্ষা করুন',
        opening: 'খুলছে',
        too_many_tries: 'অনেকবার চেষ্টা হয়েছে',
        try_later: 'কিছুক্ষণ পরে চেষ্টা করুন',
        gate_failed: 'গেট খোলেনি',
        please_retry: 'আবার চেষ্টা করুন',
        no_connection: 'সংযোগ নেই',
        clear: 'মুছুন',
        already_enrolled: 'এই ডিভাইস আগেই নিবন্ধিত',
        trigger: 'গেট খুলুন',
        invalid_code: 'অবৈধ কোড',
        daily_limit: 'দৈনিক সীমা পূর্ণ',
        window_expired: 'অ্যাক্সেস উইন্ডো শেষ',
        network_error: 'নেটওয়ার্ক ত্রুটি। আবার চেষ্টা করুন।',
        trusted_device: 'নিবন্ধিত ডিভাইস সনাক্ত হয়েছে',
        command_center: 'কমান্ড সেন্টার',
        access_codes: 'অ্যাক্সেস কোড',
        invalid_pin: 'অবৈধ পিন',
        copy_code: 'কোড কপি করুন',
        copied: 'কপি হয়েছে!',
        identifying: 'ডিভাইস শনাক্ত করা হচ্ছে...',
        device_enrollment: 'ডিভাইস নিবন্ধন',
        invited_to_join: 'আপনাকে AEGIS-এ যোগ দিতে আমন্ত্রণ জানানো হয়েছে',
        your_name: 'আপনার নাম বা ডিভাইস নাম',
        register_device: 'ডিভাইস নিবন্ধন করুন',
        registered_ok: 'ডিভাইস সফলভাবে নিবন্ধিত হয়েছে।',
        go_to_aegis: 'AEGIS-এ যান',
        invalid_invite: 'অবৈধ আমন্ত্রণ',
    },
};

// Fill missing keys with English fallback
for (const lang of Object.keys(T)) {
    if (lang === 'en') continue;
    for (const key of Object.keys(T.en)) {
        if (!T[lang][key]) T[lang][key] = T.en[key];
    }
}

// --- i18n Engine ---
let currentLang = localStorage.getItem('aegis_lang') || detectLang();

function detectLang() {
    const nav = (navigator.language || '').slice(0, 2).toLowerCase();
    return LANGS[nav] ? nav : 'en';
}

function t(key, vars) {
    let str = (T[currentLang] && T[currentLang][key]) || T.en[key] || key;
    if (vars) {
        for (const [k, v] of Object.entries(vars)) {
            str = str.replace(new RegExp(`\\{${k}\\}`, 'g'), v);
        }
    }
    return str;
}

function setLang(lang) {
    currentLang = lang;
    localStorage.setItem('aegis_lang', lang);
    document.documentElement.dir = LANGS[lang].dir;
    document.documentElement.lang = lang;
    if (typeof applyTranslations === 'function') applyTranslations();
}

function renderLangSelector(containerId, allowedLangs) {
    const el = document.getElementById(containerId);
    if (!el) return;
    const langs = allowedLangs || Object.keys(LANGS);

    // Globe button + dropdown
    const currentName = LANGS[currentLang]?.name || 'English';
    el.innerHTML = `
        <button class="lang-globe" onclick="this.parentElement.classList.toggle('lang-open')" title="Language">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="12" r="10"/>
                <path d="M2 12h20M12 2a15.3 15.3 0 014 10 15.3 15.3 0 01-4 10 15.3 15.3 0 01-4-10A15.3 15.3 0 0112 2z"/>
            </svg>
        </button>
        <div class="lang-dropdown">
            ${langs.map(l => `
                <button class="lang-option ${l === currentLang ? 'lang-selected' : ''}"
                        onclick="this.closest('.lang-bar').classList.remove('lang-open'); setLang('${l}');">
                    <span class="lang-option-label">${LANGS[l].label}</span>
                    <span class="lang-option-name">${LANGS[l].name}</span>
                </button>
            `).join('')}
        </div>`;
}

// Close dropdown on outside click
document.addEventListener('click', (e) => {
    const bar = document.getElementById('langBar');
    if (bar && !bar.contains(e.target)) bar.classList.remove('lang-open');
});

// Apply direction on load
document.documentElement.dir = LANGS[currentLang]?.dir || 'ltr';
document.documentElement.lang = currentLang;
