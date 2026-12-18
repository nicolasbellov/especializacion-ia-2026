-- 6.1 Validar duplicados del vínculo legacy
DO $$
DECLARE
  dupes INT;
BEGIN
  SELECT COUNT(*)
  INTO dupes
  FROM (
    SELECT tenant_id, user_id
    FROM professionals
    WHERE user_id IS NOT NULL
    GROUP BY tenant_id, user_id
    HAVING COUNT(*) > 1
  ) sub;

  IF dupes > 0 THEN
    RAISE EXCEPTION 'Duplicados en Professional.userId detectados';
  END IF;
END $$;

-- 6.2 Validar correspondencia de membership
DO $$
DECLARE
  missing INT;
BEGIN
  SELECT COUNT(*)
  INTO missing
  FROM professionals p
  LEFT JOIN tenant_memberships tm 
    ON p.tenant_id = tm.tenant_id AND p.user_id = tm.user_id
  WHERE p.user_id IS NOT NULL AND tm.id IS NULL;

  IF missing > 0 THEN
    RAISE EXCEPTION 'Existen professionals con userId sin membership correspondiente';
  END IF;
END $$;

-- 6.3 Validar conflictos existentes
DO $$
DECLARE
  conflict_prof INT;
  conflict_mem INT;
BEGIN
  SELECT COUNT(*)
  INTO conflict_mem
  FROM professionals p
  JOIN tenant_memberships tm 
    ON p.tenant_id = tm.tenant_id AND p.user_id = tm.user_id
  WHERE tm.professional_id IS NOT NULL AND tm.professional_id != p.id;

  IF conflict_mem > 0 THEN
    RAISE EXCEPTION 'Membership con professional_id diferente del vinculo legacy esperado';
  END IF;

  SELECT COUNT(*)
  INTO conflict_prof
  FROM tenant_memberships tm
  WHERE tm.professional_id IS NOT NULL
    AND NOT EXISTS (
      SELECT 1 FROM professionals p 
      WHERE p.id = tm.professional_id 
        AND p.tenant_id = tm.tenant_id 
        AND p.user_id = tm.user_id
    );

  IF conflict_prof > 0 THEN
    RAISE EXCEPTION 'Professional ya esta asignado a otra membership o cruza tenants';
  END IF;
END $$;

-- 6.4 Backfill de roles
INSERT INTO tenant_membership_roles (id, membership_id, role, created_at)
SELECT gen_random_uuid(), id, role, created_at
FROM tenant_memberships
ON CONFLICT (membership_id, role) DO NOTHING;

-- 6.5 Backfill del vínculo Professional
UPDATE tenant_memberships tm
SET professional_id = p.id
FROM professionals p
WHERE p.tenant_id = tm.tenant_id 
  AND p.user_id = tm.user_id
  AND tm.professional_id IS NULL;

-- 6.6 Validaciones posteriores
DO $$
DECLARE
  missing_roles INT;
  missing_links INT;
  cross_tenant INT;
  wrong_prof INT;
BEGIN
  SELECT COUNT(*) INTO missing_roles
  FROM tenant_memberships tm
  LEFT JOIN tenant_membership_roles tmr ON tm.id = tmr.membership_id AND tm.role = tmr.role
  WHERE tmr.id IS NULL;

  IF missing_roles > 0 THEN RAISE EXCEPTION 'Membership sin fila en tenant_membership_roles'; END IF;

  SELECT COUNT(*) INTO missing_links
  FROM professionals p
  LEFT JOIN tenant_memberships tm ON p.id = tm.professional_id
  WHERE p.user_id IS NOT NULL AND tm.id IS NULL;

  IF missing_links > 0 THEN RAISE EXCEPTION 'Professional vinculado no aparece en professional_id'; END IF;

  SELECT COUNT(*) INTO cross_tenant
  FROM tenant_memberships tm
  JOIN professionals p ON tm.professional_id = p.id
  WHERE tm.tenant_id != p.tenant_id;

  IF cross_tenant > 0 THEN RAISE EXCEPTION 'Vinculo cruzado entre tenants'; END IF;

  SELECT COUNT(*) INTO wrong_prof
  FROM tenant_memberships tm
  JOIN professionals p ON tm.professional_id = p.id
  WHERE p.user_id != tm.user_id;

  IF wrong_prof > 0 THEN RAISE EXCEPTION 'Membership asociada a Professional diferente del esperado'; END IF;
END $$;