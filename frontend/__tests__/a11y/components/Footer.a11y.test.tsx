import { fireEvent, render, screen } from '@testing-library/react'
import { axe } from 'jest-axe'
import { useTheme } from 'next-themes'
import Footer from 'components/Footer'

describe.each([
  { theme: 'light', name: 'light' },
  { theme: 'dark', name: 'dark' },
])('Footer a11y ($name theme)', ({ theme }) => {
  beforeEach(() => {
    ;(useTheme as jest.Mock).mockReturnValue({ theme, setTheme: jest.fn() })
    document.documentElement.classList.toggle('dark', theme === 'dark')
  })
  it('should not have any accessibility violations', async () => {
    const { container } = render(<Footer />)

    const results = await axe(container)

    expect(results).toHaveNoViolations()
  })

  it('should not have any accessibility violations when section is opened', async () => {
    const { container } = render(<Footer />)

    const button = screen.getByRole('button', { name: /Resources/ })
    fireEvent.click(button)

    const results = await axe(container)

    expect(results).toHaveNoViolations()
  })

  it('collapsed sections should have aria-hidden="true"', () => {
    render(<Footer />)

    // By default no section is open, so every footer section panel should be aria-hidden
    const allSections = document.querySelectorAll('[id^="footer-section-"]')
    expect(allSections.length).toBeGreaterThan(0)
    allSections.forEach((section) => {
      expect(section).toHaveAttribute('aria-hidden', 'true')
    })
  })

  it('opens a section via button click and verifies aria-hidden is removed', () => {
    render(<Footer />)

    const button = screen.getByRole('button', { name: /Resources/ })
    fireEvent.click(button)

    const resourcesPanel = document.getElementById('footer-section-Resources')
    expect(resourcesPanel).toHaveAttribute('aria-hidden', 'false')
  })

  it('pressing Escape when a section is open closes it and sets aria-hidden back', () => {
    render(<Footer />)

    const button = screen.getByRole('button', { name: /Resources/ })
    fireEvent.click(button)

    const resourcesPanel = document.getElementById('footer-section-Resources')
    expect(resourcesPanel).toHaveAttribute('aria-hidden', 'false')

    // Simulate Escape key
    fireEvent.keyDown(globalThis, { key: 'Escape' })

    expect(resourcesPanel).toHaveAttribute('aria-hidden', 'true')
  })
})
