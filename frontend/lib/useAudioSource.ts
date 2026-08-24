"use client";

import { useCallback, useRef, useState } from "react";
import { type AudioSourceKind, getAudioStream, isSystemAudioSupported } from "./audioSource";

export function useAudioSource() {
  const [kind, setKind] = useState<AudioSourceKind>("microphone");
  const [error, setError] = useState<string | null>(null);
  const [active, setActive] = useState(false);
  const streamRef = useRef<MediaStream | null>(null);

  const systemAudioSupported = isSystemAudioSupported();

  const acquire = useCallback(async (requestedKind: AudioSourceKind): Promise<MediaStream | null> => {
    setError(null);
    try {
      const stream = await getAudioStream(requestedKind);
      streamRef.current = stream;
      setKind(requestedKind);
      setActive(true);

      // If the browser's own "stop sharing" control ends the stream (system
      // audio especially — Chrome shows a native stop button), reflect that
      // in our state rather than silently going stale.
      stream.getTracks().forEach((track) => {
        track.addEventListener("ended", () => {
          if (streamRef.current === stream) {
            streamRef.current = null;
            setActive(false);
          }
        });
      });

      return stream;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't access the selected audio source.");
      setActive(false);
      return null;
    }
  }, []);

  const release = useCallback(() => {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    setActive(false);
  }, []);

  return { kind, setKind, error, active, systemAudioSupported, acquire, release, streamRef };
}
