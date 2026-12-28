/*
 * BhsCalibration.tsx
 * H-BRIDGE - Shared BHS keystroke calibration capture (used by register
 * flow and the enrollment wizard). Captures RAW key/mouse events via the
 * unchanged useBiometricSensor hook and forwards them for feature extraction.
 */

import React, { useEffect, useRef, useState } from 'react';
import { Fingerprint, Keyboard, MousePointer2, Loader2, CheckCircle2 } from 'lucide-react';
import { useBiometricSensor } from '../hooks/useBiometricSensor';

export interface CalibrationSession {
  key_events: Record<string, any>[];
  mouse_events: Record<string, any>[];
}

const PASSPHRASE = 'The quantum fox vaults 7 golden keys at dawn 42';

interface BhsCalibrationProps {
  sessionsRequired: number;
  minKeyEvents: number;
  busy?: boolean;
  error?: string | null;
  onComplete: (sessions: CalibrationSession[]) => void;
}

export const BhsCalibration: React.FC<BhsCalibrationProps> = ({
  sessionsRequired,
  minKeyEvents,
  busy = false,
  error = null,
  onComplete,
}) => {
  const [capturing, setCapturing] = useState(false);
  const [done, setDone] = useState<CalibrationSession[]>([]);
  const inputRef = useRef<HTMLTextAreaElement | null>(null);
  const sensor = useBiometricSensor(capturing);

  // Auto-mark "capture reached" when enough keystrokes are in the buffer.
  const captureReached = capturing && sensor.keyCount >= minKeyEvents;

  const startSession = () => {
    sensor.resetSensor();
    setCapturing(true);
    setTimeout(() => inputRef.current?.focus(), 50);
  };

  const saveSession = () => {
    const raw = sensor.getRecordedEvents();
    const session: CalibrationSession = {
      key_events: (raw.key_events as unknown as Record<string, any>[]) || [],
      mouse_events: (raw.mouse_events as unknown as Record<string, any>[]) || [],
    };
    const next = [...done, session];
    setDone(next);
    setCapturing(false);
    sensor.resetSensor();
    if (next.length >= sessionsRequired) {
      onComplete(next);
    }
  };

  useEffect(() => {
    if (captureReached && inputRef.current) {
      inputRef.current.blur();
    }
  }, [captureReached]);

  const sessionNum = done.length + 1;

  return (
    <div className="space-y-4">
      {/* Progress */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          {Array.from({ length: sessionsRequired }).map((_, i) => (
            <span
              key={i}
              className={`w-7 h-7 rounded-lg flex items-center justify-center text-[11px] font-bold border ${
                i < done.length
                  ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300'
                  : i === done.length
                  ? 'bg-cyan-500/15 border-cyan-500/40 text-cyan-300 animate-pulse'
                  : 'bg-slate-800/60 border-slate-700 text-slate-500'
              }`}
            >
              {i < done.length ? <CheckCircle2 className="w-3.5 h-3.5" /> : i + 1}
            </span>
          ))}
        </div>
        <p className="text-[11px] text-slate-400 font-mono">
          Session {Math.min(sessionNum, sessionsRequired)} / {sessionsRequired}
        </p>
      </div>

      {/* Passphrase */}
      <div className="p-4 rounded-xl bg-slate-900/70 border border-slate-700/70">
        <p className="text-[10px] uppercase tracking-widest text-slate-500 font-bold mb-2 flex items-center gap-1.5">
          <Keyboard className="w-3.5 h-3.5 text-cyan-400" /> Type this exact passphrase
        </p>
        <p className="text-base lg:text-lg text-cyan-200 font-mono tracking-wide select-none">
          {PASSPHRASE}
        </p>
      </div>

      {/* Capture box */}
      <div className="relative">
        <textarea
          ref={inputRef}
          rows={3}
          disabled={!capturing || busy}
          placeholder={
            capturing
              ? 'Type the passphrase above exactly once...'
              : 'Press "Start capture" below, then type the passphrase.'
          }
          className="w-full rounded-xl bg-[#070b14] border border-slate-700 px-4 py-3 text-sm text-slate-100 font-mono placeholder:text-slate-600 focus:outline-none focus:border-cyan-500/60 focus:ring-1 focus:ring-cyan-500/30 disabled:opacity-60 resize-none"
        />
        {capturing && !captureReached && (
          <div className="absolute inset-0 pointer-events-none rounded-xl border border-cyan-500/30 animate-pulse" />
        )}
      </div>

      {/* Live capture telemetry */}
      <div className="grid grid-cols-3 gap-2">
        <div className="p-2.5 rounded-lg bg-slate-900/60 border border-slate-800 text-center">
          <p className="text-[9px] uppercase tracking-wider text-slate-500 font-bold flex items-center justify-center gap-1">
            <Keyboard className="w-3 h-3" /> Keystrokes
          </p>
          <p className={`text-sm font-mono font-bold mt-0.5 ${captureReached ? 'text-emerald-400' : 'text-cyan-300'}`}>
            {sensor.keyCount} / {minKeyEvents}
          </p>
        </div>
        <div className="p-2.5 rounded-lg bg-slate-900/60 border border-slate-800 text-center">
          <p className="text-[9px] uppercase tracking-wider text-slate-500 font-bold flex items-center justify-center gap-1">
            <MousePointer2 className="w-3 h-3" /> Mouse
          </p>
          <p className="text-sm font-mono font-bold mt-0.5 text-cyan-300">{sensor.mouseCount}</p>
        </div>
        <div className="p-2.5 rounded-lg bg-slate-900/60 border border-slate-800 text-center">
          <p className="text-[9px] uppercase tracking-wider text-slate-500 font-bold flex items-center justify-center gap-1">
            <Fingerprint className="w-3 h-3" /> Dwell ms
          </p>
          <p className="text-sm font-mono font-bold mt-0.5 text-slate-300">
            {sensor.avgDwellTime > 0 ? sensor.avgDwellTime.toFixed(0) : '--'}
          </p>
        </div>
      </div>

      {/* Controls */}
      <div className="flex gap-2">
        {!capturing ? (
          <button
            onClick={startSession}
            disabled={busy}
            className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-cyan-500 hover:bg-cyan-400 disabled:opacity-50 text-slate-950 text-sm font-bold transition-colors"
          >
            <Keyboard className="w-4 h-4" />
            {done.length === 0 ? 'Start Capture - Session 1' : `Start Capture - Session ${sessionNum}`}
          </button>
        ) : (
          <button
            onClick={saveSession}
            disabled={!captureReached || busy}
            className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:opacity-40 disabled:cursor-not-allowed text-slate-950 text-sm font-bold transition-colors"
          >
            <CheckCircle2 className="w-4 h-4" />
            {captureReached ? `Save Session ${done.length + 1}` : `Capture ${minKeyEvents} keystrokes to continue`}
          </button>
        )}
      </div>

      {busy && (
        <p className="flex items-center justify-center gap-2 text-xs text-cyan-300">
          <Loader2 className="w-3.5 h-3.5 animate-spin" /> Extracting 21-dim BHS feature vector...
        </p>
      )}
      {error && (
        <p className="text-xs text-rose-300 bg-rose-500/10 border border-rose-500/30 rounded-lg px-3 py-2">
          {error}
        </p>
      )}
    </div>
  );
};

export default BhsCalibration;
