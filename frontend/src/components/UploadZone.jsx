import React, { useCallback, useRef, useState } from 'react'

export default function UploadZone({ onUpload, t, busy, preview }) {
  const inputRef = useRef(null)
  const [drag, setDrag] = useState(false)

  const handleFiles = useCallback((files) => {
    const file = files?.[0]
    if (!file) return
    onUpload(file)
  }, [onUpload])

  return (
    <section
      className={`upload-zone ${drag ? 'drag' : ''}`}
      onDragOver={(e) => { e.preventDefault(); setDrag(true) }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => { e.preventDefault(); setDrag(false); handleFiles(e.dataTransfer.files) }}
      onClick={() => inputRef.current?.click()}
    >
      <input
        ref={inputRef}
        type="file"
        accept="image/png,image/jpeg"
        style={{ display: 'none' }}
        onChange={(e) => handleFiles(e.target.files)}
      />
      <div className="upload-content">
        <div className="title neon-text">{t.uploadTitle}</div>
        <div className="desc">{t.uploadDesc}</div>
        <div className="badges">
          <span className="chip chip-cyan">{t.divine}</span>
          <span className="chip chip-green">{t.instant}</span>
          <span className="chip chip-magenta">{t.bonus}</span>
        </div>
        {busy && (
          <>
            <div className="spinner neon-spin" />
            <div className="progress">
              <div className="bar" />
            </div>
          </>
        )}
        {preview && (
          <div className="preview pop-in">
            <img src={preview} alt="preview" />
            {busy && <div className="scanlines" />}
          </div>
        )}
      </div>
    </section>
  )
}

