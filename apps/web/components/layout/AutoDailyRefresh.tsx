'use client';

import { useEffect, useRef } from 'react';
import { useRouter } from 'next/navigation';

export function AutoDailyRefresh() {
  const router = useRouter();
  const dayRef = useRef(new Date().toDateString());
  const hourRef = useRef(new Date().getHours());

  useEffect(() => {
    const timer = window.setInterval(() => {
      const now = new Date();
      const nowDay = now.toDateString();
      const nowHour = now.getHours();
      const dayChanged = nowDay !== dayRef.current;
      const hourChanged = nowHour !== hourRef.current;

      if (dayChanged || hourChanged) {
        dayRef.current = nowDay;
        hourRef.current = nowHour;
        router.refresh();
      }
    }, 15 * 60 * 1000);

    return () => window.clearInterval(timer);
  }, [router]);

  return null;
}
