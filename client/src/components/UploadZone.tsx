import { FormEvent, useEffect, useRef, useState } from 'react';
import { AlertCircle, Camera, ClipboardPaste, FileText, Loader2, UploadCloud, X } from 'lucide-react';
import { UIStrings } from '../i18n/translations';
import { workspaceCopy } from '../i18n/workspaceCopy';

interface UploadZoneProps {
  t: UIStrings;
  copy: (typeof workspaceCopy)['en'];
  isLoading: boolean;
  error: string | null;
  onFileSelect: (file: File) => void;
  onTextAnalyze: (text: string, title: string) => void;
}

const acceptedTypes = ['application/pdf', 'image/png', 'image/jpeg', 'image/webp', 'text/plain'];

export function UploadZone({ t, copy, isLoading, error, onFileSelect, onTextAnalyze }: UploadZoneProps) {
  const fileInput = useRef<HTMLInputElement>(null);
  const cameraInput = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [tab, setTab] = useState<'upload' | 'paste'>('upload');
  const [dragging, setDragging] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const [text, setText] = useState('');
  const [title, setTitle] = useState('');
  const [cameraOpen, setCameraOpen] = useState(false);
  const [cameraReady, setCameraReady] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);

  function selectFile(file?: File) {
    if (!file || isLoading) return;
    setLocalError(null);
    if (!acceptedTypes.includes(file.type) && !/\.(pdf|png|jpe?g|webp|txt)$/i.test(file.name)) {
      setLocalError(t.uploadUnsupported);
      return;
    }
    if (file.size > 15 * 1024 * 1024) {
      setLocalError(t.uploadTooLarge);
      return;
    }
    onFileSelect(file);
  }

  function submitText(event: FormEvent) {
    event.preventDefault();
    if (text.trim().length < 20 || isLoading) return;
    setLocalError(null);
    onTextAnalyze(text.trim(), title.trim() || 'Pasted legal text');
  }

  function closeCamera() {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    setCameraOpen(false);
    setCameraReady(false);
    setCameraError(null);
  }

  function openCamera() {
    setLocalError(null);
    setCameraReady(false);
    setCameraError(null);
    setCameraOpen(true);
  }

  function choosePhotoInstead() {
    closeCamera();
    cameraInput.current?.click();
  }

  function capturePhoto() {
    const video = videoRef.current;
    if (!video || !video.videoWidth || !video.videoHeight) return;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const context = canvas.getContext('2d');
    if (!context) {
      setCameraError(copy.cameraError);
      return;
    }
    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (!blob) {
          setCameraError(copy.cameraError);
          return;
        }
        const file = new File([blob], `camera-${Date.now()}.jpg`, { type: 'image/jpeg' });
        closeCamera();
        selectFile(file);
      },
      'image/jpeg',
      0.92
    );
  }

  useEffect(() => {
    if (!cameraOpen) return;
    let cancelled = false;
    let localStream: MediaStream | null = null;
    setCameraReady(false);
    setCameraError(null);

    async function startCamera() {
      if (!window.isSecureContext) {
        if (!cancelled) setCameraError(copy.cameraInsecure);
        return;
      }
      if (!navigator.mediaDevices?.getUserMedia) {
        if (!cancelled) setCameraError(copy.cameraUnavailable);
        return;
      }
      try {
        localStream = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: { ideal: 'environment' },
            width: { ideal: 1920 },
            height: { ideal: 1080 },
          },
          audio: false,
        });
        if (cancelled) {
          localStream.getTracks().forEach((track) => track.stop());
          return;
        }
        streamRef.current = localStream;
        const video = videoRef.current;
        if (video) {
          video.srcObject = localStream;
          try {
            await video.play();
          } catch {
            // Muted inline playback normally starts automatically.
          }
        }
      } catch (err) {
        if (cancelled) return;
        const name = err instanceof DOMException ? err.name : '';
        if (name === 'NotAllowedError' || name === 'SecurityError') {
          setCameraError(copy.cameraPermission);
        } else if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
          setCameraError(copy.cameraUnavailable);
        } else if (name === 'NotReadableError' || name === 'TrackStartError') {
          setCameraError(copy.cameraInUse);
        } else {
          setCameraError(copy.cameraError);
        }
      }
    }

    void startCamera();

    return () => {
      cancelled = true;
      localStream?.getTracks().forEach((track) => track.stop());
      if (streamRef.current === localStream) streamRef.current = null;
    };
  }, [cameraOpen, copy]);

  useEffect(() => {
    if (!cameraOpen) return;
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') closeCamera();
    }
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [cameraOpen]);

  return (
    <section className="premium-card rounded-3xl border border-[#e3dccf] bg-[#fffefa] p-5 sm:p-7">
      <h2 className="font-serif text-2xl font-bold">{copy.inputTitle}</h2>
      <p className="mt-1 text-sm text-slate-600">{copy.inputSubtitle}</p>
      <div className="mt-5 flex gap-5 border-b border-slate-200" role="tablist">
        {(['upload', 'paste'] as const).map(id =>
          <button key={id} type="button" role="tab" aria-selected={tab === id} onClick={() => { setTab(id); setLocalError(null); }}
            className={`inline-flex items-center gap-2 border-b-2 pb-3 text-sm font-semibold ${tab === id ? 'border-[#a66a21] text-[#17263a]' : 'border-transparent text-slate-500 hover:text-[#17263a]'}`}>
            {id === 'upload' ? <UploadCloud className="h-4 w-4" /> : <ClipboardPaste className="h-4 w-4" />}
            {copy[id]}
          </button>)}
      </div>
      {tab === 'upload' ? (
        <div onDragOver={e => { e.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)}
          onDrop={e => { e.preventDefault(); setDragging(false); selectFile(e.dataTransfer.files[0]); }}
          className={`mt-5 rounded-2xl border-2 border-dashed px-4 py-9 text-center sm:py-11 ${dragging ? 'border-[#a66a21] bg-amber-50' : 'border-[#d7c8ad] bg-[#fbf7ef]'}`}>
          <input ref={fileInput} type="file" accept=".pdf,.png,.jpg,.jpeg,.webp,.txt" className="hidden"
            onChange={e => { selectFile(e.target.files?.[0]); e.target.value = ''; }} />
          <input ref={cameraInput} type="file" accept="image/*" capture="environment" className="hidden"
            onChange={e => { selectFile(e.target.files?.[0]); e.target.value = ''; }} />
          {isLoading ? <div role="status" className="flex flex-col items-center gap-3 py-5"><Loader2 className="h-8 w-8 animate-spin text-[#a66a21]" />{t.analyzing}</div> : <>
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl border border-[#e5d0aa] bg-[#f6ecd9] text-[#805016] shadow-sm"><UploadCloud className="h-7 w-7" /></div>
            <h3 className="mt-4 text-lg font-semibold">{copy.drop}</h3>
            <p className="mt-1 text-sm text-slate-600">{copy.or}</p>
            <div className="mt-5 flex flex-wrap justify-center gap-2">
              <button type="button" onClick={() => fileInput.current?.click()} className="inline-flex items-center gap-2 primary-action rounded-xl bg-[#17263a] px-5 py-2.5 text-sm font-semibold text-white hover:bg-slate-700"><FileText className="h-4 w-4" />{copy.browse}</button>
              <button type="button" onClick={openCamera} className="inline-flex items-center gap-2 rounded-xl border border-[#d5d5cb] bg-white px-4 py-2.5 text-sm font-semibold hover:bg-slate-50"><Camera className="h-4 w-4" />{copy.camera}</button>
            </div>
            <p className="mt-5 text-xs text-slate-500">{copy.formats}</p>
          </>}
        </div>
      ) : (
        <form onSubmit={submitText} className="mt-5 space-y-3">
          <label className="block text-sm font-semibold">{copy.documentTitle}
            <input value={title} onChange={e => setTitle(e.target.value)} maxLength={120} placeholder={copy.documentTitle}
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 font-normal" />
          </label>
          <textarea aria-label={copy.paste} value={text} onChange={e => setText(e.target.value)} rows={8} placeholder={t.pastePlaceholder}
            className="w-full rounded-xl border border-slate-300 p-3 text-sm" />
          <button disabled={isLoading || text.trim().length < 20} className="primary-action rounded-xl bg-[#17263a] px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-40">
            {isLoading ? t.analyzing : t.pasteButton}
          </button>
        </form>
      )}
      {(localError || error) && <div role="alert" className="mt-4 flex gap-2 rounded-xl bg-red-50 p-3 text-sm text-red-800"><AlertCircle className="h-5 w-5 shrink-0" />{localError || error}</div>}

      {cameraOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={copy.cameraTitle}
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4 backdrop-blur-sm"
        >
          <div className="w-full max-w-xl overflow-hidden rounded-2xl bg-white shadow-2xl">
            <div className="flex items-center justify-between gap-3 border-b border-slate-200 px-5 py-3.5">
              <div className="flex items-center gap-2">
                <Camera className="h-4 w-4 text-[#a66a21]" />
                <h3 className="text-sm font-bold text-[#17263a]">{copy.cameraTitle}</h3>
              </div>
              <button
                type="button"
                onClick={closeCamera}
                aria-label={copy.cameraCancel}
                className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-800"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="p-5">
              {cameraError ? (
                <div role="alert" className="flex gap-2 rounded-xl bg-red-50 p-3.5 text-sm text-red-800">
                  <AlertCircle className="h-5 w-5 shrink-0" />
                  <span>{cameraError}</span>
                </div>
              ) : (
                <div className="relative overflow-hidden rounded-xl bg-slate-900">
                  <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    muted
                    onLoadedMetadata={() => setCameraReady(true)}
                    className="max-h-[60vh] w-full object-contain"
                  />
                  {!cameraReady && (
                    <div role="status" className="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-slate-900/80 text-xs text-white">
                      <Loader2 className="h-6 w-6 animate-spin text-[#D97706]" />
                      {copy.cameraStarting}
                    </div>
                  )}
                </div>
              )}
              <p className="mt-3 text-xs leading-relaxed text-slate-500">{copy.cameraHint}</p>
              <div className="mt-4 flex flex-wrap justify-end gap-2">
                {cameraError && (
                  <button
                    type="button"
                    onClick={choosePhotoInstead}
                    className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    {copy.cameraFallback}
                  </button>
                )}
                <button
                  type="button"
                  onClick={closeCamera}
                  className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
                >
                  {copy.cameraCancel}
                </button>
                {!cameraError && (
                  <button
                    type="button"
                    onClick={capturePhoto}
                    disabled={!cameraReady}
                    className="inline-flex items-center gap-2 rounded-xl bg-[#17263a] px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700 disabled:opacity-40"
                  >
                    <Camera className="h-4 w-4" />
                    {copy.cameraCapture}
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
