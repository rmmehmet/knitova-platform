import { useSyncExternalStore } from "react";

const never = () => () => {};

/** False on the server and during the first render, when the browser's own settings are unknown. */
export const useMounted = () =>
  useSyncExternalStore(
    never,
    () => true,
    () => false,
  );
