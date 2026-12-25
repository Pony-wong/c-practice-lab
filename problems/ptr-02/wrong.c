#include <stdio.h>

void charge(int *battery, int add) {
    int now = *battery + add;
    if (now > 100) {
        *battery = 100;
    }
}

int main(void) {
    int battery, add;
    scanf("%d %d", &battery, &add);
    charge(&battery, add);
    printf("%d\n", battery);
    return 0;
}
