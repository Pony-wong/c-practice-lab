#include <stdio.h>

int main(void) {
    int price, count, paid;
    scanf("%d %d %d", &price, &count, &paid);
    printf("%d\n", paid - price * count);
    return 0;
}
