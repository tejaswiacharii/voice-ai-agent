SELECT t.name AS technician,
       COUNT(*) AS total_visits,
       string_agg(to_char(f.slot, 'HH24:MI') || ' ' || c.name,
                  ', ' ORDER BY f.slot) AS schedule
FROM final_schedule f
JOIN technicians t ON t.technician_id = f.technician_id
JOIN customers c ON c.customer_id = f.customer_id
WHERE f.visit_date = CURRENT_DATE + 1
GROUP BY t.technician_id, t.name
ORDER BY t.name;