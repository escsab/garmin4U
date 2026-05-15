import type { NextConfig } from 'next';

const nextConfig: NextConfig = {
  reactStrictMode: true,
  experimental: {
    // Workaround: disable segment explorer in devtools to avoid intermittent
    // React Client Manifest runtime errors in local dev.
    devtoolSegmentExplorer: false,
  },
};

export default nextConfig;
