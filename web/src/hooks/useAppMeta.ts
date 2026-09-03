import { useEffect, useState } from 'react'

import api from '@/api'
import { APP_META_UPDATED_EVENT, defaultAppMeta } from '@/utils/appMeta'
import type { ApplicationSettings } from '@/types/api'

export const useAppMeta = (): ApplicationSettings => {
  const [appMeta, setAppMeta] = useState<ApplicationSettings>(defaultAppMeta)

  useEffect(() => {
    let active = true

    const handleMetaUpdated = (event: Event) => {
      const detail = (event as CustomEvent<Partial<ApplicationSettings>>).detail
      setAppMeta((current) => ({
        ...current,
        ...(detail || {}),
      }))
    }

    window.addEventListener(APP_META_UPDATED_EVENT, handleMetaUpdated)

    api.auth.getAppMeta()
      .then((response) => {
        if (!active) {
          return
        }

        setAppMeta((current) => ({
          ...current,
          ...(response.data || {}),
        }))
      })
      .catch(() => undefined)

    return () => {
      active = false
      window.removeEventListener(APP_META_UPDATED_EVENT, handleMetaUpdated)
    }
  }, [])

  return appMeta
}
