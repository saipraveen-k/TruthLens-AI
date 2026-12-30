import { create } from 'zustand';
import { createJSONStorage, persist } from 'zustand/middleware';

export const useSession = create(
  persist(
    (set) => ({
      user: null,
      token: null,
      signIn: ({ user, access_token }) => set({ user, token: access_token }),
      signOut: () => {
        useLastCheck.getState().clear();
        set({ user: null, token: null });
      },
    }),
    { name: 'truthlens-session' },
  ),
);

// The last result stays until the tab is closed, so reloading the page doesn't lose it
export const useLastCheck = create(
  persist(
    (set) => ({
      result: null,
      show: (result) => set({ result }),
      clear: () => set({ result: null }),
    }),
    { name: 'truthlens-last-check', storage: createJSONStorage(() => sessionStorage) },
  ),
);
