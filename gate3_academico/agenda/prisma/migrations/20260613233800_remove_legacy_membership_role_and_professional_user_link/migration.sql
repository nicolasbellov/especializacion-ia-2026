-- DropForeignKey
ALTER TABLE "professionals" DROP CONSTRAINT "professionals_user_id_fkey";

-- DropIndex
DROP INDEX "professionals_user_id_idx";

-- AlterTable
ALTER TABLE "professionals" DROP COLUMN "user_id";

-- AlterTable
ALTER TABLE "tenant_memberships" DROP COLUMN "role";
