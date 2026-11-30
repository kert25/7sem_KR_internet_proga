import { useEffect, useMemo, useState } from 'react'

export type Route =
  | { name: 'catalog' }
  | { name: 'algorithm'; slug: string; attemptId: number | null }
  | { name: 'attempts' }
  | { name: 'auth' }
  | { name: 'not-found' }

/** Parse `#/algorithm/maximum-in-list?attempt=3` into a route description. */
export function parseRoute(hash: string): Route {
  const withoutHash = hash.startsWith('#') ? hash.slice(1) : hash
  const [pathPart, queryPart] = withoutHash.split('?')
  const segments = pathPart.split('/').filter((segment) => segment.length > 0)
  const query = new URLSearchParams(queryPart ?? '')

  if (segments.length === 0) {
    return { name: 'catalog' }
  }

  if (segments[0] === 'algorithm' && segments[1] !== undefined) {
    const attemptId = Number(query.get('attempt'))
    return {
      name: 'algorithm',
      slug: segments[1],
      attemptId: Number.isInteger(attemptId) && attemptId > 0 ? attemptId : null,
    }
  }

  if (segments[0] === 'attempts') {
    return { name: 'attempts' }
  }

  if (segments[0] === 'login') {
    return { name: 'auth' }
  }

  return { name: 'not-found' }
}

export function navigate(path: string): void {
  window.location.hash = path
}

export function useRoute(): Route {
  const [hash, setHash] = useState(() => window.location.hash)

  useEffect(() => {
    const handler = () => setHash(window.location.hash)
    window.addEventListener('hashchange', handler)
    return () => window.removeEventListener('hashchange', handler)
  }, [])

  return useMemo(() => parseRoute(hash), [hash])
}
