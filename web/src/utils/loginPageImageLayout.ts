import type { CSSProperties } from 'react'

export const LOGIN_PAGE_IMAGE_MIN_ZOOM = 1
export const LOGIN_PAGE_IMAGE_MAX_ZOOM = 3

/** 登录页背景图的变换参数（缩放与锚点位置百分比）。 */
export interface LoginPageImageTransform {
  zoom: number
  positionX: number
  positionY: number
}

export const LOGIN_PAGE_IMAGE_DEFAULT_TRANSFORM = Object.freeze({
  zoom: 1,
  positionX: 50,
  positionY: 50,
}) as LoginPageImageTransform

/** `getLoginPageImageLayout` 的计算结果（均为 px 值）。 */
export interface LoginPageImageLayout {
  width: number
  height: number
  x: number
  y: number
  availableX: number
  availableY: number
}

const clamp = (value: number, min: number, max: number): number => Math.min(Math.max(value, min), max)

const roundTo = (value: number, digits = 2): number => {
  const factor = 10 ** digits
  return Math.round(value * factor) / factor
}

export const normalizeLoginPageImageTransform = (value: Partial<LoginPageImageTransform> = {}): LoginPageImageTransform => {
  const zoom = Number(value.zoom)
  const positionX = Number(value.positionX)
  const positionY = Number(value.positionY)

  return {
    zoom: roundTo(clamp(Number.isFinite(zoom) ? zoom : LOGIN_PAGE_IMAGE_DEFAULT_TRANSFORM.zoom, LOGIN_PAGE_IMAGE_MIN_ZOOM, LOGIN_PAGE_IMAGE_MAX_ZOOM)),
    positionX: roundTo(clamp(Number.isFinite(positionX) ? positionX : LOGIN_PAGE_IMAGE_DEFAULT_TRANSFORM.positionX, 0, 100)),
    positionY: roundTo(clamp(Number.isFinite(positionY) ? positionY : LOGIN_PAGE_IMAGE_DEFAULT_TRANSFORM.positionY, 0, 100)),
  }
}

export const getLoginPageImageLayout = ({
  frameWidth,
  frameHeight,
  imageWidth,
  imageHeight,
  mode = 'contain',
  zoom = LOGIN_PAGE_IMAGE_DEFAULT_TRANSFORM.zoom,
  positionX = LOGIN_PAGE_IMAGE_DEFAULT_TRANSFORM.positionX,
  positionY = LOGIN_PAGE_IMAGE_DEFAULT_TRANSFORM.positionY,
}: {
  frameWidth: number
  frameHeight: number
  imageWidth: number
  imageHeight: number
  mode?: string
  zoom?: number
  positionX?: number
  positionY?: number
}): LoginPageImageLayout | null => {
  if (!frameWidth || !frameHeight || !imageWidth || !imageHeight || mode === 'repeat') {
    return null
  }

  const normalized = normalizeLoginPageImageTransform({ zoom, positionX, positionY })
  let baseWidth = frameWidth
  let baseHeight = frameHeight

  if (mode === 'cover' || mode === 'contain') {
    const scale =
      mode === 'cover'
        ? Math.max(frameWidth / imageWidth, frameHeight / imageHeight)
        : Math.min(frameWidth / imageWidth, frameHeight / imageHeight)

    baseWidth = imageWidth * scale
    baseHeight = imageHeight * scale
  }

  const width = baseWidth * normalized.zoom
  const height = baseHeight * normalized.zoom
  const availableX = frameWidth - width
  const availableY = frameHeight - height
  const x = availableX * (normalized.positionX / 100)
  const y = availableY * (normalized.positionY / 100)

  return {
    width,
    height,
    x,
    y,
    availableX,
    availableY,
  }
}

export const getLoginPageImagePositionPercentFromOffset = (offset: number, availableSpace: number, fallback = 50): number => {
  if (!Number.isFinite(availableSpace) || Math.abs(availableSpace) < 0.0001) {
    return fallback
  }

  return roundTo(clamp((offset / availableSpace) * 100, 0, 100))
}

export const buildLoginPageImageRepeatStyle = (
  src: string,
  { zoom, positionX, positionY }: Partial<LoginPageImageTransform> = {}
): CSSProperties => {
  const normalized = normalizeLoginPageImageTransform({ zoom, positionX, positionY })

  return {
    backgroundImage: `url("${src}")`,
    backgroundPosition: `${normalized.positionX}% ${normalized.positionY}%`,
    backgroundRepeat: 'repeat',
    backgroundSize: `${Math.max(48, Math.round(160 * normalized.zoom))}px auto`,
  }
}
