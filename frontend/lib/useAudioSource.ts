"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  type AudioSourceKind,
  getAudioStream,
  isSystemAudioSupported,
} from "./audioSource";

export function useAudioSource() {
  const [kind, setKind] = useState<AudioSourceKind>("microphone");
  const [error, setError] = useState<string | null>(null);
  const [active, setActive] = useState(false);

  // Important:
  // Do not access navigator during the initial render.
  // Otherwise server HTML and client HTML can differ and cause
  // a React hydration error.
  const [systemAudioSupported, setSystemAudioSupported] = useState(false);

  const streamRef = useRef<MediaStream | null>(null);

  useEffect(() => {
    setSystemAudioSupported(isSystemAudioSupported());
  }, []);

  const acquire = useCallback(
    async (requestedKind: AudioSourceKind): Promise<MediaStream | null> => {
      setError(null);

      try {
        const stream = await getAudioStream(requestedKind);

        streamRef.current = stream;
        setKind(requestedKind);
        setActive(true);

        for (const track of stream.getTracks()) {
          track.addEventListener("ended", () => {
            if (streamRef.current === stream) {
              streamRef.current = null;
              setActive(false);
            }
          });
        }

        return stream;
      } catch (err) {
        const message =
          err instanceof Error
            ? err.message
            : "Couldn't access the selected audio source.";

        setError(message);
        setActive(false);

        return null;
      }
    },
    [],
  );

  const release = useCallback(() => {
    const stream = streamRef.current;

    if (stream) {
      for (const track of stream.getTracks()) {
        track.stop();
      }
    }

    streamRef.current = null;
    setActive(false);
  }, []);

  return {
    kind,
    setKind,
    error,
    active,
    systemAudioSupported,
    acquire,
    release,
    streamRef,
  };
}
