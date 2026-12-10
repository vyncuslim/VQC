'use strict';
(() => {
  const PIN = 'c78bcc47cad5153c34beb2c1a10e543add0a85397eb61f1e118c2b35542a43af';
  const SIZE = 67191;
  const LIMIT = 1048576;
  const file = document.getElementById('archive');
  const check = document.getElementById('check');
  const clear = document.getElementById('clear');
  const result = document.getElementById('result');
  const supported = globalThis.isSecureContext && !!globalThis.crypto?.subtle;
  let epoch = 0;
  const update = () => {
    ++epoch;
    check.disabled = !supported || !file.files?.length;
    result.textContent = supported ? (file.files?.length ? 'Ready to calculate SHA-256 locally.' : 'Select a file to begin.') : 'Unavailable: HTTPS and Web Crypto are required. Use the offline checksum command.';
  };
  file.addEventListener('change', update);
  clear.addEventListener('click', () => { file.value = ''; update(); });
  check.addEventListener('click', async () => {
    const chosen = file.files?.[0];
    if (!supported || !chosen) return;
    const run = ++epoch;
    check.disabled = true;
    result.textContent = 'Calculating locally...';
    try {
      if (chosen.size > LIMIT) throw new Error('File exceeds the 1 MiB limit.');
      const bytes = await chosen.arrayBuffer();
      if (bytes.byteLength !== chosen.size || bytes.byteLength > LIMIT) throw new Error('Unexpected file size.');
      const digest = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), x => x.toString(16).padStart(2, '0')).join('');
      if (run !== epoch) return;
      const match = digest === PIN && bytes.byteLength === SIZE;
      result.textContent = (match ? 'MATCH — pinned archive bytes verified. Not security certification.' : 'MISMATCH — do not use this archive as the pinned release.') + '\nSHA-256: ' + digest + '\nBytes: ' + bytes.byteLength;
    } catch (err) {
      if (run === epoch) result.textContent = 'CHECK FAILED — ' + (err instanceof Error ? err.message : 'Unable to read the file.');
    } finally {
      if (run === epoch) check.disabled = !supported || !file.files?.length;
    }
  });
  update();
})();

'use strict';
(() => {
  const byId = id => document.getElementById(id);
  const alg = byId('sig-algorithm'), message = byId('sig-message'), key = byId('sig-key'), signature = byId('sig-value');
  const verify = byId('sig-verify'), demo = byId('sig-demo'), clear = byId('sig-clear'), output = byId('sig-result');
  const sizes = Object.freeze({'ML-DSA-65': 3309, 'Ed25519': 64});
  const available = globalThis.isSecureContext && !!globalThis.crypto?.subtle;
  let epoch = 0;
  function setReady() {
    const chosen = Object.hasOwn(sizes, alg.value);
    verify.disabled = !available || !chosen || ![message,key,signature].every(e => e.files?.length === 1);
    demo.disabled = !available || !chosen;
  }
  function reset() {
    ++epoch;
    setReady();
    output.textContent = available ? 'Select the algorithm and three public test files, or run a local demonstration.' : 'UNAVAILABLE — HTTPS and Web Crypto are required. Use the offline OpenSSL instructions.';
  }
  [alg,message,key,signature].forEach(e => e.addEventListener('change',reset));
  clear.addEventListener('click', () => { [message,key,signature].forEach(e => { e.value = ''; }); reset(); });
  async function read(file, min, max, label) {
    if (!file || !Number.isSafeInteger(file.size) || file.size < min || file.size > max) throw new Error(label + ' has an invalid size.');
    const bytes = await file.arrayBuffer();
    if (bytes.byteLength !== file.size) throw new Error(label + ' changed during reading.');
    return bytes;
  }
  async function run(mode) {
    if (!available || !Object.hasOwn(sizes,alg.value)) return;
    const selected = alg.value;
    const files = [message,key,signature].map(e=>e.files?.[0]);
    if (mode === 'files' && files.some(f=>!f)) return;
    const ticket = ++epoch;
    verify.disabled = demo.disabled = true;
    output.textContent = 'Checking locally…';
    try {
      const subtle = globalThis.crypto.subtle;
      let result;
      if (mode === 'demo') {
        const pair = await subtle.generateKey(selected, false, ['sign','verify']);
        const msg = new TextEncoder().encode('VQC-R32 synthetic signature demonstration v1');
        const sig = await subtle.sign(selected,pair.privateKey,msg);
        const tampered = msg.slice(); tampered[0] ^= 1;
        const [good,bad] = await Promise.all([subtle.verify(selected,pair.publicKey,sig,msg),subtle.verify(selected,pair.publicKey,sig,tampered)]);
        result = good === true && bad === false && sig.byteLength === sizes[selected] ? 'DEMO PASS — valid signature accepted; modified message rejected.' : 'DEMO FAILED — unexpected cryptographic result.';
      } else {
        const [msg,pub,sig] = await Promise.all([read(files[0],0,1048576,'Message'),read(files[1],1,4096,'Public key'),read(files[2],sizes[selected],sizes[selected],'Signature')]);
        const publicKey = await subtle.importKey('spki',pub,selected,false,['verify']);
        const ok = await subtle.verify(selected,publicKey,sig,msg);
        result = ok === true ? 'VALID — signature matches the exact message and supplied public key.' : 'INVALID — signature verification did not succeed.';
      }
      if (ticket === epoch) output.textContent = result + '\nAlgorithm: ' + selected + '\nNot proof of signer identity, authorization, certificate trust or VQC security.';
    } catch (e) {
      if (ticket !== epoch) return;
      output.textContent = (e?.name === 'NotSupportedError' ? 'UNSUPPORTED — this runtime does not implement ' + selected + '. No fallback was performed. Use OpenSSL 3.5+ offline.' : 'CHECK FAILED — invalid input or runtime error. No positive verification result.') + '\nAlgorithm: ' + selected;
    } finally { if (ticket === epoch) setReady(); }
  }
  verify.addEventListener('click',()=>run('files'));
  demo.addEventListener('click',()=>run('demo'));
  reset();
})();
