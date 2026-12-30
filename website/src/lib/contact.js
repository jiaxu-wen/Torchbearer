import { contactEmail, tr } from './catalogue.js';

// Use the same citation in the online form, mail apps and copied message.
export function contactDetails(lang, paper, work) {
  const t = (en, zh) => tr(lang, en, zh);
  const reference = paper?.doi || work?.id || '';
  const title = paper?.title || work?.title;
  const subject = `Torchbearer · ${reference || t('Research enquiry', '研究交流')}`;
  const citation = title ? `${title}\n${reference}` : t('Paper title or DOI (optional):', '论文题名或 DOI（选填）：');
  const body = t(
    `Hello,\n\n${citation}\n\nQuestion, comment or collaboration proposal:\n\nBest regards,\n`,
    `您好！\n\n${citation}\n\n问题、建议或合作想法：\n\n署名：\n`
  );
  const template = t(`To: ${contactEmail}\nSubject: ${subject}`, `收件人：${contactEmail}\n主题：${subject}`) + `\n\n${body}`;
  const fields = `subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
  const address = encodeURIComponent(contactEmail);
  return {
    reference, subject, template,
    mailto: `mailto:${contactEmail}?${fields}`,
    gmail: `https://mail.google.com/mail/?view=cm&fs=1&to=${address}&su=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`,
    outlook: `https://outlook.live.com/mail/0/deeplink/compose?to=${address}&${fields}`,
  };
}
