import { chromium } from 'playwright-core';

const url = process.argv[2];

(async () => {
    let browser;
    try {
        // الاتصال بالمحرك مع مهلة زمنية (Timeout)
        browser = await chromium.connectOverCDP('ws://127.0.0.1:9222', { timeout: 20000 });
        const page = await browser.newPage();

        // استخدام domcontentloaded لتجاوز ثقل الإعلانات
        await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });

        const result = {
            title: await page.title().catch(() => "بدون عنوان"),
            content: await page.content().catch(() => ""),
            url: url,
            processed_at: new Date().toISOString()
        };

        process.stdout.write(JSON.stringify(result));
    } catch (e) {
        // في حال الفشل، نرسل خطأ منظماً بدلاً من كسر العملية
        process.stdout.write(JSON.stringify({
            error: e.message,
            url: url,
            content: "",
            status: "failed"
        }));
    } finally {
        if (browser) await browser.close();
        process.exit(0); // الخروج دائماً بسلام لمنع Python Traceback
    }
})();