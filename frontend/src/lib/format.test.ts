import { describe, expect, it } from 'vitest'

import { countryName, formatSalary, relativeTime } from './format'

describe('formatSalary', () => {
  it('formats ranges, single values and open ends', () => {
    expect(formatSalary(120000, 150000, 'USD')).toBe('$120K – $150K')
    expect(formatSalary(90000, 90000, 'USD')).toBe('$90K')
    expect(formatSalary(null, 80000, 'EUR')).toBe('up to €80K')
    expect(formatSalary(70000, null, null)).toBe('from 70K')
    expect(formatSalary(null, null, 'USD')).toBe('—')
  })

  it('survives an invalid currency code', () => {
    expect(formatSalary(1000, 2000, 'XX1')).toContain('XX1')
  })
})

describe('relativeTime', () => {
  it('uses the largest fitting unit', () => {
    const now = new Date('2026-12-15T12:00:00Z')
    expect(relativeTime('2026-12-14T12:00:00Z', now)).toBe('yesterday')
    expect(relativeTime('2026-12-15T09:00:00Z', now)).toBe('3 hours ago')
    expect(relativeTime('2026-12-15T11:59:50Z', now)).toBe('just now')
  })
})

describe('countryName', () => {
  it('expands ISO codes and keeps free text', () => {
    expect(countryName('CO')).toBe('Colombia')
    expect(countryName('LATAM')).toBe('LATAM')
    expect(countryName(null)).toBe('Anywhere')
  })
})
