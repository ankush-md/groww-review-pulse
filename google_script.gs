/**
 * Review Pulse: runs inside YOUR Google account. Appends approved entries to one Google Doc and creates unsent Gmail drafts.
 * It cannot send mail: there is no send call. Every request must carry the shared secret.
 * First run setup() once, click Allow, and copy the secret from the log.
 */
function setup() {
  const p = PropertiesService.getScriptProperties();
  if (!p.getProperty('DOC')) p.setProperty('DOC', DocumentApp.create('Groww Review Pulse: team notes').getId());
  if (!p.getProperty('SECRET')) p.setProperty('SECRET', Utilities.getUuid() + Utilities.getUuid());
  console.log('Doc: https://docs.google.com/document/d/' + p.getProperty('DOC'));
  console.log('SCRIPT_SECRET: ' + p.getProperty('SECRET'));
}

function doPost(e) {
  const out = (o) => ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
  const p = PropertiesService.getScriptProperties(), lock = LockService.getScriptLock();
  try {
    const q = JSON.parse(e.postData.contents);
    if (!p.getProperty('SECRET') || q.secret !== p.getProperty('SECRET')) return out({ ok: false, error: 'not allowed' });
    lock.waitLock(20000);
    const seen = 'done:' + q.action + ':' + q.id;
    if (p.getProperty(seen)) return out({ ok: true, duplicate: true });
    if (q.action === 'append') {
      const doc = DocumentApp.openById(p.getProperty('DOC')), b = doc.getBody();
      b.appendParagraph(String(q.title)).setHeading(DocumentApp.ParagraphHeading.HEADING2);
      String(q.text).split('\n').forEach((t) => b.appendParagraph(t).setHeading(DocumentApp.ParagraphHeading.NORMAL));
      doc.saveAndClose();
    } else if (q.action === 'draft') {
      const b64 = (s) => Utilities.base64Encode(s, Utilities.Charset.UTF_8);
      const raw = 'MIME-Version: 1.0\r\nSubject: =?UTF-8?B?' + b64(String(q.subject).replace(/[\r\n]/g, ' ')) + '?=\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n' + b64(String(q.body));
      Gmail.Users.Drafts.create({ message: { raw: Utilities.base64EncodeWebSafe(raw) } }, 'me');
    } else return out({ ok: false, error: 'unknown action' });
    p.setProperty(seen, '1');
    return out({ ok: true });
  } catch (x) { return out({ ok: false, error: String(x).slice(0, 100) }); } finally { try { lock.releaseLock(); } catch (x) {} }
}
