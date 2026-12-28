import { useCallback, useEffect, useRef, useState } from 'react';

export interface RawKeyEvent {
  Key: string;
  Event: 'keydown' | 'keyup';
  Epoch: number;
}

export interface RawMouseEvent {
  Event: 'movement';
  Coordinates: [number, number];
  Epoch: number;
  MovementID: number;
}

const MAX_KEY_EVENTS = 120;

export function useBiometricSensor(isActive: boolean = false) {
  const [keyCount, setKeyCount] = useState<number>(0);
  const [mouseCount, setMouseCount] = useState<number>(0);
  const [currentVelocity, setCurrentVelocity] = useState<number>(0);
  const [avgDwellTime, setAvgDwellTime] = useState<number>(0);

  const keyEventsRef = useRef<RawKeyEvent[]>([]);
  const mouseEventsRef = useRef<RawMouseEvent[]>([]);
  const movementIdRef = useRef<number>(1);
  const lastMousePosRef = useRef<{ x: number; y: number; time: number } | null>(null);
  const activeDownKeysRef = useRef<Map<string, number>>(new Map());
  const dwellTimesRef = useRef<number[]>([]);

  const pushTrimmedKeyEvent = useCallback((event: RawKeyEvent) => {
    const next = [...keyEventsRef.current, event];
    if (next.length > MAX_KEY_EVENTS) {
      let trimmed = next.slice(-MAX_KEY_EVENTS);
      if (trimmed.length > 1 && trimmed[0].Event === 'keyup') {
        trimmed = trimmed.slice(1);
      }
      keyEventsRef.current = trimmed;
    } else {
      keyEventsRef.current = next;
    }
  }, []);

  const resetSensor = useCallback(() => {
    keyEventsRef.current = [];
    mouseEventsRef.current = [];
    activeDownKeysRef.current.clear();
    dwellTimesRef.current = [];
    lastMousePosRef.current = null;
    movementIdRef.current = 1;
    setKeyCount(0);
    setMouseCount(0);
    setCurrentVelocity(0);
    setAvgDwellTime(0);
  }, []);

  useEffect(() => {
    if (!isActive) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      // Don't intercept function keys or refresh, ignore OS auto-repeats from held keys
      if (['F5', 'F12', 'Tab'].includes(e.key) || e.repeat) return;

      const now = performance.now() / 1000.0;
      if (!activeDownKeysRef.current.has(e.key)) {
        activeDownKeysRef.current.set(e.key, now);
      }

      pushTrimmedKeyEvent({
        Key: e.key,
        Event: 'keydown',
        Epoch: now,
      });

      setKeyCount((c) => c + 1);
    };

    const handleKeyUp = (e: KeyboardEvent) => {
      if (['F5', 'F12', 'Tab'].includes(e.key)) return;

      const now = performance.now() / 1000.0;
      const downTime = activeDownKeysRef.current.get(e.key);
      if (downTime !== undefined) {
        const dwell = now - downTime;
        if (dwell > 0.02 && dwell < 1.5) {
          dwellTimesRef.current.push(dwell);
          const sum = dwellTimesRef.current.reduce((a, b) => a + b, 0);
          setAvgDwellTime(Math.round((sum / dwellTimesRef.current.length) * 1000));
        }
        activeDownKeysRef.current.delete(e.key);
      }

      pushTrimmedKeyEvent({
        Key: e.key,
        Event: 'keyup',
        Epoch: now,
      });
    };

    let sampleCounter = 0;
    const handleMouseMove = (e: MouseEvent) => {
      sampleCounter++;
      // Subsample mouse movement every 2nd event to balance fidelity and payload
      if (sampleCounter % 2 !== 0) return;

      const now = performance.now() / 1000.0;
      const x = e.clientX;
      const y = e.clientY;

      if (lastMousePosRef.current) {
        const dx = x - lastMousePosRef.current.x;
        const dy = y - lastMousePosRef.current.y;
        const dt = now - lastMousePosRef.current.time;

        // If user paused mouse (>120ms), that marks the end of a stroke segment
        if (dt > 0.12) {
          movementIdRef.current += 1;
        }

        if (dt > 0.005) {
          const dist = Math.hypot(dx, dy);
          const speed = Math.round(dist / dt);
          setCurrentVelocity(speed);
        }
      }

      lastMousePosRef.current = { x, y, time: now };

      mouseEventsRef.current.push({
        Event: 'movement',
        Coordinates: [x, y],
        Epoch: now,
        MovementID: movementIdRef.current,
      });

      // Keep recent mouse movements focused (max 150 points)
      if (mouseEventsRef.current.length > 150) {
        mouseEventsRef.current = mouseEventsRef.current.slice(-150);
      }

      setMouseCount((c) => c + 1);
    };

    window.addEventListener('keydown', handleKeyDown);
    window.addEventListener('keyup', handleKeyUp);
    window.addEventListener('mousemove', handleMouseMove);

    return () => {
      window.removeEventListener('keydown', handleKeyDown);
      window.removeEventListener('keyup', handleKeyUp);
      window.removeEventListener('mousemove', handleMouseMove);
    };
  }, [isActive]);

  return {
    keyCount,
    mouseCount,
    currentVelocity,
    avgDwellTime,
    resetSensor,
    getRecordedEvents: () => ({
      key_events: keyEventsRef.current,
      mouse_events: mouseEventsRef.current,
    }),
  };
}
