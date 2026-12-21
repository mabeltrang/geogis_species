# El tipo de veda de CODECHOCO ("indefinida (solo municipios de Riosucio, Unguía y
# Acandí)") tiene 58 letras: con 30 fallaba en PostgreSQL (SQLite no mide el largo).

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('forest', '0003_vedas_por_car'),
    ]

    operations = [
        migrations.AlterField(
            model_name='vedacar',
            name='tipo',
            field=models.CharField(blank=True, max_length=100, verbose_name='Tipo de veda'),
        ),
    ]
