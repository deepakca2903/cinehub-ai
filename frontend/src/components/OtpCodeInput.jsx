import { useRef } from 'react'

function OtpCodeInput({ value, onChange, disabled = false, length = 6 }) {
  const inputRefs = useRef([])
  const digits = Array.from({ length }, (_, idx) => value[idx] || '')

  const focusBox = (idx) => {
    const el = inputRefs.current[idx]
    if (el) el.focus()
  }

  const updateAt = (index, rawChar) => {
    const cleaned = rawChar.replace(/\D/g, '')
    if (!cleaned) {
      const next = [...digits]
      next[index] = ''
      onChange(next.join(''))
      return
    }

    const next = [...digits]
    const chars = cleaned.slice(0, length - index).split('')
    chars.forEach((char, offset) => {
      next[index + offset] = char
    })
    onChange(next.join(''))

    const nextFocus = Math.min(index + chars.length, length - 1)
    focusBox(nextFocus)
  }

  const handleKeyDown = (index, event) => {
    if (event.key === 'Backspace' && !digits[index] && index > 0) {
      focusBox(index - 1)
    } else if (event.key === 'ArrowLeft' && index > 0) {
      focusBox(index - 1)
    } else if (event.key === 'ArrowRight' && index < length - 1) {
      focusBox(index + 1)
    }
  }

  const handlePaste = (event) => {
    event.preventDefault()
    const pasted = event.clipboardData.getData('text').replace(/\D/g, '').slice(0, length)
    if (!pasted) return
    onChange(pasted)
    focusBox(Math.min(pasted.length, length - 1))
  }

  return (
    <div className="flex items-center justify-between gap-2 sm:gap-2.5" onPaste={handlePaste}>
      {digits.map((digit, index) => (
        <input
          key={index}
          ref={(el) => {
            inputRefs.current[index] = el
          }}
          type="text"
          inputMode="numeric"
          autoComplete={index === 0 ? 'one-time-code' : 'off'}
          maxLength={1}
          disabled={disabled}
          value={digit}
          onChange={(event) => updateAt(index, event.target.value)}
          onKeyDown={(event) => handleKeyDown(index, event)}
          aria-label={`OTP digit ${index + 1}`}
          className="h-12 w-full rounded-xl border border-white/12 bg-[#080a11] text-center font-mono text-lg font-bold text-amber-300 transition focus:border-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-400/25 disabled:opacity-60 sm:h-14 sm:text-xl"
        />
      ))}
    </div>
  )
}

export default OtpCodeInput
