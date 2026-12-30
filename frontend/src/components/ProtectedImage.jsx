import { useEffect, useState } from "react";
import { screeningsApi } from "../api/client";

/**
 * Fetches JWT-protected images through Axios and renders them via a temporary Object URL.
 * Revokes the Object URL on cleanup to prevent browser memory leaks.
 */
export default function ProtectedImage({ apiUrl, alt, className = "" }) {
  const [blobUrl, setBlobUrl] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let active = true;
    let createdUrl = null;

    if (!apiUrl) return;
    setError(false);

    screeningsApi
      .fetchImageBlobUrl(apiUrl)
      .then((url) => {
        if (!active) {
          URL.revokeObjectURL(url);
          return;
        }
        createdUrl = url;
        setBlobUrl(url);
      })
      .catch(() => {
        if (active) setError(true);
      });

    return () => {
      active = false;
      if (createdUrl) URL.revokeObjectURL(createdUrl);
    };
  }, [apiUrl]);

  if (error) {
    return (
      <div className="flex items-center justify-center h-56 bg-slate-100 rounded-lg text-xs text-slate-500">
        Unable to load image
      </div>
    );
  }

  if (!blobUrl) {
    return (
      <div className="flex items-center justify-center h-56 bg-slate-100 rounded-lg text-xs text-slate-500 animate-pulse">
        Loading image...
      </div>
    );
  }

  return <img src={blobUrl} alt={alt} className={className} />;
}
