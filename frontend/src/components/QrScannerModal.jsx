import React, { useEffect, useRef, useState } from 'react';
import { Html5Qrcode } from 'html5-qrcode';
import { Camera, X } from 'lucide-react';

export default function QrScannerModal({ onDetected, onClose }) {
  const [error, setError] = useState('');
  const scannerRef = useRef(null);

  useEffect(() => {
    const readerId = 'pulsehr-qr-reader';
    const html5Qr = new Html5Qrcode(readerId);
    scannerRef.current = html5Qr;

    html5Qr
      .start(
        { facingMode: 'environment' },
        { fps: 10, qrbox: { width: 230, height: 230 } },
        (decodedText) => {
          html5Qr
            .stop()
            .catch(() => {})
            .finally(() => onDetected(decodedText));
        },
        () => {}
      )
      .catch((err) => {
        setError(
          'Camera unavailable or permission denied (' +
            (err?.message || err) +
            '). You can also scan directly with your phone camera app or paste the QR URL/token below.'
        );
      });

    return () => {
      if (scannerRef.current?.isScanning) {
        scannerRef.current.stop().catch(() => {});
      }
    };
  }, [onDetected]);

  return (
    <div className="modal-backdrop">
      <div className="modal-card" style={{ maxWidth: 460 }}>
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: 14,
          }}
        >
          <h3 style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Camera size={18} /> Scan Company QR Code
          </h3>
          <button className="btn btn-outline" onClick={onClose}>
            <X size={16} />
          </button>
        </div>
        {error && <div className="alert alert-error">{error}</div>}
        <div
          id="pulsehr-qr-reader"
          style={{
            width: '100%',
            borderRadius: 12,
            overflow: 'hidden',
            background: '#000',
          }}
        />
        <p style={{ color: 'var(--muted)', fontSize: '0.85rem', marginTop: 12 }}>
          Point your camera at the rotating QR code displayed on the office kiosk while connected
          to company Wi-Fi.
        </p>
      </div>
    </div>
  );
}
