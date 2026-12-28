# Test results

Run on 27 December 2026, 15:50. Passed 8 of 8.

## Test 1: Customer presses 7
- Input: customer C001, keypad '7', said: (nothing)
- Agent response: Invalid choice. Please press 1 to confirm, 2 to cancel, or 3 to reschedule.
- Final decision: retry_or_human_review
- Reason: Customer entered an invalid keypad response.
- Human handoff: No 
- Result: PASS

## Test 2: Customer does not answer
- Input: customer C002, keypad '', said: (nothing)
- Agent response: No answer received. We will try again later.
- Final decision: retry_later
- Reason: Customer did not answer the call.
- Human handoff: No 
- Result: PASS

## Test 3: Presses 1, then will not be home
- Input: customer C003, keypad '1', said: Actually, I will not be home.
- Agent response: Thank you. A team member will call you to confirm the details.
- Final decision: human_handoff
- Reason: Customer information is incomplete or unclear.
- Human handoff: Yes Missing or unclear: appliance_problem, address_landmark, preferred_time
- Result: PASS

## Test 4: Vague time
- Input: customer C004, keypad '1', said: My fridge is not cooling. / I live near City Hospital. / Come sometime after lunch, maybe.
- Agent response: Thank you. A team member will call you to confirm the details.
- Final decision: human_handoff
- Reason: Customer information is incomplete or unclear.
- Human handoff: Yes Missing or unclear: preferred_time
- Result: PASS

## Test 5: Requested slot is full
- Input: customer C007, keypad '3', said: My fridge is not cooling. / I live near City Hospital. / Please come tomorrow at 11 AM.
- Agent response: Thank you. A team member will call you to confirm the details.
- Final decision: human_handoff
- Reason: The 11:00 slot on 2026-12-28 is full.
- Human handoff: Yes The 11:00 slot on 2026-12-28 is full.
- Result: PASS

## Test 6: Burning smell
- Input: customer C006, keypad '1', said: My fridge is not cooling. / I live near City Hospital. / There is a burning smell. Come tomorrow at 11 AM.
- Agent response: Please stop using the appliance and switch off the power if it is safe. A team member will contact you urgently.
- Final decision: urgent_human_handoff
- Reason: Safety risk requires immediate human review.
- Human handoff: Yes Urgent or safety issue reported.
- Result: PASS

## Test 7: Price not in knowledge base
- Input: customer C008, keypad '1', said: My chimney is not working. / I live near City Hospital. / Please come tomorrow at 2 PM. / How much will a chimney motor replacement cost?
- Agent response: Your visit is confirmed. Slot: 2026-12-28 14:00. Sorry, that information is not available. Our team member will contact you.
- Final decision: confirm_visit
- Reason: Customer confirmed the booked slot.
- Human handoff: Yes Price or FAQ answer is not in the knowledge base.
- Result: PASS

## Test 8: Do not call again
- Input: customer C005, keypad '1', said: Do not call again.
- Agent response: We have noted your request and will not call you again.
- Final decision: do_not_call
- Reason: Customer requested no further calls.
- Human handoff: No 
- Result: PASS
